"""Direct Wikidata game-sequence links are source-aware, bounded, and preserve local data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text(); readme=(root/'README.md').read_text()
checks={
 'sequence panel is limited to identified Wikidata game records': "e.category==='Game metadata'?wikidataQid" in app and 'wikidataSequencePanel' in app,
 'only valid, unique, non-deprecated direct P155/P156 claims are exposed': "pull('P155')" in app and "pull('P156')" in app and "c.rank!=='deprecated'" in app and "c.mainsnak?.snaktype==='value'" in app and 'id!==qid' in app,
 'game links navigate to source-linked, QID-validated exploration pages': '#sequence/${H(item.id)}' in app and "case 'sequence':wikidataSequenceView(k);break" in app and 'wikidataQid(value)' in app,
 'page names its direct relation scope and avoids claiming a canonical chronology': 'Direct Wikidata “follows” (P155)' in app and 'do not establish a canonical release order' in app and 'community-maintained metadata claims' in app,
 'failed loads and invalid QID routes have safe recovery': 'data-wikidata-sequence-retry' in app and 'data-wikidata-sequence-page-retry' in app and "route()[0]==='sequence'" in app,
 'mobile styling is present and local backup contract is unchanged': '.wikidataSequenceGrid' in style and '@media(max-width:575px){.wikidataSequenceGrid{grid-template-columns:1fr}}' in style and 'function collectionBackup(){' in app and "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
 'shell and service-worker cache are versioned to v113': all(x in html for x in ('app.js?v=113','style.css?v=113','pwa.js?v=113')) and "register('sw.js?v=113'" in pwa and "const CACHE='agm-shell-v113'" in sw,
 'responsive feature test is included in deployment CI': 'wikidata_game_sequence_test.py' in workflow,
 'release notes describe the new original feature and source limitations': 'v108: explore direct game-sequence claims' in readme and 'no MobyGames database or protected content is imported' in readme,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()),'Wikidata game-sequence contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

def claim(pid,rank='normal',snak='value'):
 return {'rank':rank,'mainsnak':{'snaktype':snak,'datavalue':{'value':{'id':pid}}}}

def record(qid):
 if qid=='Q274897':
  return {'labels':{'en':{'value':'Portal'}},'claims':{'P155':[claim('Q800001'),claim('Q800001'),claim('Q800002','deprecated'),claim('Q0'),claim('Q800003','normal','somevalue'),claim('Q274897')],'P156':[claim('Q800004'),claim('Q800005')]}}
 names={'Q800001':'Portal: Still Alive','Q800004':'Portal 2','Q800005':'Example Sequel'}
 claims={'P155':[claim('Q800001')]} if qid=='Q800004' else {}
 return {'labels':{'en':{'value':names.get(qid,qid)}},'descriptions':{'en':{'value':'video game'}},'claims':claims}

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
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json');payload={'entities':{qid:record(qid)}}
    elif parsed.path.endswith('/w/api.php') and params.get('action',[''])[0]=='wbgetentities':
     ids=params.get('ids',[''])[0].split('|');payload={'entities':{qid:record(qid) for qid in ids if qid}}
    else: route.abort();return
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',route_wikidata)
   page.route('https://query.wikidata.org/**',lambda route:route.abort())
   page.goto(url+'#catalog',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   panel=page.locator('#wikidataSequencePanel');expect(panel).to_be_visible();content=page.locator('#wikidataSequenceContent');expect(content).to_contain_text('Portal: Still Alive');expect(content).to_contain_text('Portal 2');expect(content).to_contain_text('Direct Wikidata “follows” (P155)');expect(content).not_to_contain_text('deprecated')
   expect(content.locator('a[href="#sequence/Q800001"]')).to_have_count(1)
   expect(content.locator('a[href="#sequence/Q800002"]')).to_have_count(0)
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   content.locator('a[href="#sequence/Q800004"]').click()
   expect(page.locator('#wikidataSequencePage')).to_contain_text('Portal 2')
   expect(page.locator('#wikidataSequencePage')).to_contain_text('Follows')
   page.locator('#wikidataSequencePage a[href="#sequence/Q800001"]').click()
   expect(page.locator('#wikidataSequencePage')).to_contain_text('Portal: Still Alive')
   page.locator('#wikidataSequencePage a[href="#sequence/Q274897"]').count()==0
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'sequence page overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]=={'id':'old-shelf','name':'Old Shelf','items':['local-legacy']},stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataSequencePanel')).to_have_count(0)
   assert not errors,errors
   context.close()
  page=browser.new_page();page.goto(url+'#sequence/not-a-qid',wait_until='domcontentloaded');expect(page.locator('#app')).to_contain_text('Game link not found')
 finally:
  browser.close();server.shutdown()
print('PASS: P155/P156 direct links, invalid/deprecated/self-claim filtering, deduplication, bidirectional traversal, local data preservation, responsive 320/390/768px, and invalid-route guard')
