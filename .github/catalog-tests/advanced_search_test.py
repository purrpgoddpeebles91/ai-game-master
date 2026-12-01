"""Combined Wikidata discovery: query safety, 25-record pagination, portable links, local tracking."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading, tempfile
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[2]
assert 'advanced-search.js?v=113' in (ROOT/'index.html').read_text()
assert "'advanced-search.js'" in (ROOT/'sw.js').read_text()
assert "case 'advanced':window.ProbyAdvanced.show(k);break;" in (ROOT/'app.js').read_text()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT));threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

def binding(n):
 return {'game':{'value':f'http://www.wikidata.org/entity/Q{900000+n}'},'gameLabel':{'value':f'Test game {n:02d}'},'gameDescription':{'value':'Fixture video game'},'earliestDate':{'value':'1995-01-01T00:00:00Z'}}
with sync_playwright() as p:
 browser=p.chromium.launch()
 try:
  for width in (320,390,768,1440):
   context=browser.new_context(viewport={'width':width,'height':1000})
   context.add_init_script("localStorage.setItem('agm:shelf',JSON.stringify({'legacy':{id:'legacy',title:'Untouched',source:'local',category:'Game',url:'https://example.org/legacy'}}));localStorage.setItem('agm:collections',JSON.stringify([{id:'old',name:'Old collection',items:['legacy']}]));")
   page=context.new_page();errors=[];queries=[];fail_next=[False]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def entity(route):
    params=parse_qs(urlparse(route.request.url).query)
    if params.get('action')==['wbsearchentities']:
     payload={'search':[{'id':'Q188642','label':'Game Boy Advance','description':'Nintendo handheld game console'},{'id':'Q0','label':'Invalid'},{'id':'Q123','label':'<img src=x onerror=alert(1)>','description':'Literal metadata'}]}
    else: payload={'entities':{}}
    route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps(payload))
   def sparql(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0];queries.append(query)
    if fail_next[0]:fail_next[0]=False;route.fulfill(status=503,body='unavailable',headers={'access-control-allow-origin':'*'});return
    start=26 if 'FILTER(STR(?game) >' in query else 1
    payload={'results':{'bindings':[binding(n) for n in range(start,29 if start==26 else 27)]}}
    route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',entity);page.route('https://query.wikidata.org/sparql?*',sparql)
   page.goto(url+'#advanced',wait_until='domcontentloaded');expect(page.locator('#advancedForm')).to_be_visible()
   page.locator('#advancedRun').click();expect(page.locator('#advancedStatus')).to_contain_text('Choose at least one');assert len(queries)==0
   page.locator('#advancedFind-platform').fill('Game Boy');page.locator('[data-advanced-find="platform"]').click();expect(page.locator('[data-advanced-pick="platform"]')).to_have_count(2)
   expect(page.locator('#advancedOptions-platform img')).to_have_count(0)
   page.locator('[data-advanced-pick="platform"]').first.click();expect(page.locator('#advancedSelected-platform')).to_contain_text('Q188642')
   page.locator('#advancedFrom').fill('2000');page.locator('#advancedTo').fill('1990');page.locator('#advancedRun').click();expect(page.locator('#advancedStatus')).to_contain_text('first year');assert len(queries)==0
   page.locator('#advancedFrom').fill('1990');page.locator('#advancedTo').fill('2005');page.locator('#advancedRun').click()
   expect(page.locator('#advancedCount')).to_have_text('25 loaded records');expect(page.locator('#advancedMore')).to_be_visible();assert len(queries)==1
   assert '?game wdt:P400 wd:Q188642.' in queries[0] and 'SELECT DISTINCT ?game' in queries[0]
   assert '1990-01-01T00:00:00Z' in queries[0] and '2006-01-01T00:00:00Z' in queries[0] and 'LIMIT 26' in queries[0]
   assert page.locator('#advancedResults [data-detail]').count()==25
   page.locator('#advancedResults [data-save]').first.click();page.locator('#advancedResults [data-compare]').first.click()
   saved=page.evaluate("JSON.parse(localStorage.getItem('agm:shelf'))");assert 'legacy' in saved and 'wikidata:Q900001' in saved
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:compare'))[0].id")=='wikidata:Q900001'
   page.locator('#advancedResults [data-detail]').first.click();expect(page.locator('#detailBody h2')).to_have_text('Test game 01');page.locator('#detail form[method=dialog] button').click()
   fail_next[0]=True;page.locator('#advancedMore').click();expect(page.locator('#advancedStatus')).to_contain_text('loaded records are kept');expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
   page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records');expect(page.locator('#advancedMore')).to_be_hidden();assert 'Q900025' in queries[-1]
   assert page.locator('#advancedResults [data-detail]').count()==28
   page.locator('#advancedShare').click();expect(page.locator('#advancedShareBox')).to_be_visible();shared=page.locator('#advancedShareUrl').input_value();assert 'platform=Q188642' in shared and 'from=1990' in shared and 'legacy' not in shared
   before=len(queries);page.reload(wait_until='domcontentloaded');expect(page.locator('#advancedSelected-platform')).to_contain_text('Game Boy Advance');expect(page.locator('#advancedFrom')).to_have_value('1990');assert len(queries)==before
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow {width}'
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:collections'))[0].items[0]")=='legacy'
   if width==390:page.screenshot(path=str(Path(tempfile.gettempdir())/'proby-v113-mobile.png'),full_page=True)
   if width==1440:page.screenshot(path=str(Path(tempfile.gettempdir())/'proby-v113-desktop.png'),full_page=True)
   page.locator('#advancedReset').click();expect(page.locator('#advancedSelected-platform')).to_contain_text('No platform');expect(page.locator('#advancedCount')).to_have_text('0 loaded records')
   # All four facets are ANDed; entity injection and malformed cursors cannot enter SPARQL.
   checks=page.evaluate('''()=>{const f=ProbyAdvanced.decode('platform=Q188642&genre=Q100&developer=Q200&publisher=Q300&from=2000&to=2001');const q=ProbyAdvanced.query(f);let bad=false;try{ProbyAdvanced.query({...f,platform:{id:'Q1.} UNION {?x ?y ?z}',label:'bad'}})}catch{bad=true}return {q,bad,decoded:ProbyAdvanced.decode('platform=Q0&genre=Q1%22&from=oops')}}''')
   assert all(f'?game wdt:{prop} wd:{ident}.' in checks['q'] for prop,ident in [('P400','Q188642'),('P136','Q100'),('P178','Q200'),('P123','Q300')]);assert checks['bad'] and checks['decoded']['platform'] is None and checks['decoded']['genre'] is None
   assert not errors,errors
   context.close()
  print('PASS: combined direct claims, entity lookup/escaping, dates, injection guards, 25+3 pagination, retry retention, inspect/save/compare, shared filters, no auto-query, reset, preserved collection, 320/390/768/1440px')
 finally:browser.close();server.shutdown()
