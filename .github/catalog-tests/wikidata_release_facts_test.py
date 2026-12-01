"""Live-style Wikidata platform and publication-date facts are scoped and responsive."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'only Wikidata game entries with valid QIDs request this panel': "e.source==='magazine'&&['Wikidata','Wikidata · CC0'].includes(e.provider)&&e.category==='Game metadata'?wikidataQid(e.id.replace(/^wikidata(?::|-(?:series|genre):|-)/,'')):''" in app and "id=\"wikidataReleasePanel\"" in app,
 'platforms come from Wikidata P400 and publication dates from P577': "entityIds('P400')" in app and 'claims.P577' in app,
 'deprecated claims and unparseable dates are excluded; Wikidata precision is respected': "c.rank!=='deprecated'" in app and 'wikidataDateLabel' in app and 'precision>=11' in app and 'precision>=10' in app,
 'platform labels are source-linked, escaped and bounded': "slice(0,12)" in app and 'H(item.id)' in app and 'H(item.label)' in app and 'View source record' in app,
 'missing fields and lookup failures are described without claiming absence': 'No platform claims listed in this Wikidata record.' in app and 'No publication-date claims listed in this Wikidata record.' in app and 'missing claims do not establish' in app,
 'lookup can be retried and stale responses cannot overwrite another game': 'data-wikidata-facts-retry' in app and "$('#detailBody')?.dataset.detailEntryId!==entryId" in app,
 'panel has responsive layout': '.wikidataFactsGrid' in style and '@media(max-width:420px)' in style,
 'v112 assets and service worker invalidate old cached UI': 'app.js?v=112' in html and 'style.css?v=112' in html and "register('sw.js?v=112'" in pwa and "const CACHE='agm-shell-v112'" in sw,
 'feature is included in deployment CI': 'wikidata_release_facts_test.py' in workflow,
 'collection and backup schema are unchanged': 'function collectionBackup(){' in app and "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata release/platform facts contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

def claims():
 def entity(pid):return {'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':pid}}}}
 def date(value,precision):return {'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'time':value,'precision':precision}}}}
 return {'P178':[entity('Q193559')],'P123':[entity('Q193559')],'P179':[entity('Q200')],'P136':[entity('Q300')], 'P400':[entity('Q100'),entity('Q101'),{'rank':'deprecated','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q102'}}}}], 'P577':[date('+1994-00-00T00:00:00Z',9),date('+1995-02-00T00:00:00Z',10),date('+1996-03-12T00:00:00Z',11),date('bad',11)]}

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600)
   context.add_init_script("localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'Saved safely',source:'local',category:'Game',url:'https://example.org/game'}}));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Old Shelf',items:['local-legacy']}]));")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def route_wikidata(route):
    parsed=urlparse(route.request.url);params=parse_qs(parsed.query)
    if 'Special:EntityData/' in parsed.path:
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json')
     payload={'entities':{qid:{'claims':claims()}}}
    elif parsed.path.endswith('/w/api.php') and params.get('action',[''])[0]=='wbgetentities':
     ids=params.get('ids',[''])[0].split('|');labels={'Q100':'Nintendo Switch','Q101':'PC','Q102':'Should Not Appear','Q193559':'Valve','Q200':'Example Series','Q300':'Action game'}
     payload={'entities':{qid:{'labels':{'en':{'value':labels.get(qid,qid)}}} for qid in ids if qid}}
    else:
     route.abort();return
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',route_wikidata)
   page.route('https://query.wikidata.org/**',lambda r:r.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':[]},'results':{'bindings':[]}})))
   page.goto(url+'#catalog',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   panel=page.locator('#wikidataReleasePanel');expect(panel).to_be_visible();expect(panel).to_contain_text('Nintendo Switch');expect(panel).to_contain_text('PC');expect(panel).not_to_contain_text('Should Not Appear')
   expect(panel).to_contain_text('1994');expect(panel).to_contain_text('1995-02');expect(panel).to_contain_text('1996-03-12');expect(panel).not_to_contain_text('bad')
   expect(panel.get_by_role('link',name='Nintendo Switch')).to_have_attribute('href','https://www.wikidata.org/wiki/Q100')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]['id']=='old-shelf',stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataReleasePanel')).to_have_count(0)
   assert not errors,errors
   context.close()
 finally:
  browser.close();server.shutdown()
print('PASS: exact platform/date claims, precision-aware dates, Wikidata source links, no deprecated/invalid claims, local-data safety, and responsive details at 320/390/768px')
