"""Award-linked Wikidata discovery uses direct, bounded CC0 claims and preserves tracking."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text(); readme=(root/'README.md').read_text()
checks={
 'award claims exclude deprecated, malformed and non-value statements': "entityIds('P166').slice(0,8)" in app and "c.rank!=='deprecated'" in app and "c.mainsnak?.snaktype==='value'" in app,
 'game record details render safe source-linked award labels and browse route': 'Awards listed' in app and '#awards/${H(item.id)}' in app and 'wikidataExternal' in app,
 'award browse query requires direct P166 and video-game type, capped at 100': 'wdt:P166 wd:${qid}' in app and 'wdt:P31 wd:Q7889' in app and 'LIMIT 100' in app,
 'results are deduplicated, QID-validated, linked and partial coverage is explicit': 'wikidataQid(String(row.game?.value' in app and 'seen.has(id)' in app and 'not exhaustive coverage' in app and 'not a complete award history' in app,
 'award route rejects invalid ids and has retry recovery': "case 'awards':wikidataAwardsView(k);break" in app and 'data-wikidata-award-retry' in app and "route()[0]==='awards'" in app,
 'responsive metadata cards and mobile layout rules exist': '.wikidataFactsGrid' in style and '@media(max-width:420px)' in style and '.grid' in style,
 'current shell refreshes installed assets': all(x in html for x in ('app.js?v=109','style.css?v=109','pwa.js?v=109')) and "register('sw.js?v=109'" in pwa and "const CACHE='agm-shell-v109'" in sw,
 'award regression runs in deployment CI': 'wikidata_awards_test.py' in workflow,
 'release notes preserve attribution and note limits': 'v105: browse games linked to listed awards' in readme and 'Wikidata CC0' in readme,
 'local library and collection backup schema remain intact': 'function collectionBackup(){' in app and "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata awards contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

def claim(pid,rank='normal',snak='value'):
 return {'rank':rank,'mainsnak':{'snaktype':snak,'datavalue':{'value':{'id':pid}}}}

def record(qid):
 if qid=='Q274897':
  return {'labels':{'en':{'value':'Portal'}},'claims':{'P166':[claim('Q900001'),claim('Q900001'),claim('Q900002','deprecated'),claim('Q0'),claim('Q900003','normal','somevalue')]}}
 if qid=='Q900001': return {'labels':{'en':{'value':'Example Game Award'}},'descriptions':{'en':{'value':'video game award'}}}
 if qid=='Q900002': return {'labels':{'en':{'value':'Deprecated Award'}}}
 return {'labels':{'en':{'value':qid}}}

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[];seen_queries=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600)
   context.add_init_script("localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'Saved safely',source:'local',category:'Game',url:'https://example.org/game'}}));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Old Shelf',items:['local-legacy']}]));")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def route_wikidata(route):
    parsed=urlparse(route.request.url);params=parse_qs(parsed.query)
    if 'Special:EntityData/' in parsed.path:
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json');payload={'entities':{qid:record(qid)}}
    elif parsed.path.endswith('/w/api.php') and params.get('action',[''])[0]=='wbgetentities':
     ids=params.get('ids',[''])[0].split('|');payload={'entities':{qid:record(qid) for qid in ids if qid}}
    else:
     route.abort();return
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',route_wikidata)
   def route_query(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0];seen_queries.append(query)
    assert 'wdt:P166 wd:Q900001' in query and 'wdt:P31 wd:Q7889' in query and 'LIMIT 100' in query,query
    rows=[{'game':{'value':'http://www.wikidata.org/entity/Q1001'},'gameLabel':{'value':'Portal'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Half-Life'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Duplicate Half-Life'}},{'game':{'value':'http://www.wikidata.org/entity/Q1003'}}]
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':['game','gameLabel']},'results':{'bindings':rows}}))
   page.route('https://query.wikidata.org/**',route_query)
   page.goto(url+'#catalog',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   facts=page.locator('#wikidataReleasePanel');expect(facts).to_be_visible();expect(facts).to_contain_text('Example Game Award');expect(facts).not_to_contain_text('Deprecated Award');expect(facts).to_contain_text('Awards listed')
   facts.get_by_role('link',name='Example Game Award · browse linked games ↗').click()
   expect(page.locator('#wikidataAwardPage')).to_contain_text('Games linked to this award')
   results=page.locator('#wikidataAwardGames');expect(results).to_contain_text('Portal');expect(results).to_contain_text('Half-Life');expect(results).to_have_count(1);expect(results.locator('article')).to_have_count(3)
   results.locator('button[data-detail="wikidata-award:Q1003"]').click();expect(page.locator('#detail')).to_be_visible();expect(page.locator('#detailBody h2')).to_have_text('Q1003')
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   expect(page.locator('#wikidataAwardPage')).to_contain_text('not a complete award history')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   assert page.locator('#wikidataAwardGames').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),f'cards overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]=={'id':'old-shelf','name':'Old Shelf','items':['local-legacy']},stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata · CC0',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataReleasePanel')).to_have_count(0)
   assert not errors,errors
   context.close()
  page=browser.new_page();page.goto(url+'#awards/not-a-qid',wait_until='domcontentloaded');expect(page.locator('#app')).to_contain_text('Award not found')
 finally:
  browser.close();server.shutdown()
assert len(seen_queries)==3,seen_queries
print('PASS: P166 filtering/labeling, direct bounded game query, de-duplication and title fallback; safe collection import state and responsive detail/browse pages at 320/390/768px; invalid route guard')
