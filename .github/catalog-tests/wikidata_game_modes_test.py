"""Wikidata game-mode browsing stays scoped, source-linked, and responsive."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'only validated Wikidata game records get mode details': "e.source==='magazine'&&['Wikidata','Wikidata · CC0'].includes(e.provider)&&e.category==='Game metadata'?wikidataQid(e.id.replace(/^wikidata(?::|-(?:series|genre):|-)/,'')):''" in app and 'id="wikidataReleasePanel"' in app,
 'mode claims come from non-deprecated P404 and are bounded': "entityIds('P404').slice(0,8)" in app and "c.rank!=='deprecated'" in app,
 'linked games query direct P404 and video-game type, bounded to 100': 'wdt:P404 wd:${qid}' in app and 'wdt:P31 wd:Q7889' in app and 'LIMIT 100' in app,
 'links and labels are escaped and source metadata is explicit': 'H(item.id)' in app and 'H(item.label)' in app and 'Wikidata · CC0' in app and 'Open full query' in app,
 'missing claims and partial coverage do not overclaim': 'No game-mode claims listed in this Wikidata record.' in app and 'not an exhaustive catalogue' in app and 'not online availability, compatibility' in app,
 'game-mode routes reject malformed QIDs and retry lookup failures': "case 'modes':wikidataModesView(k);break" in app and 'data-wikidata-mode-retry' in app and 'wikidataQid(value)' in app,
 'responsive details and card layouts are supported': '.wikidataFactsGrid' in style and '@media(max-width:420px)' in style and '.grid' in style,
 'current shell refreshes installed shell': 'app.js?v=113' in html and 'style.css?v=113' in html and 'pwa.js?v=113' in html and "register('sw.js?v=113'" in pwa and "const CACHE='agm-shell-v113'" in sw,
 'feature is part of deployment CI': 'wikidata_game_modes_test.py' in workflow,
 'private collection backup schema remains unchanged': 'function collectionBackup(){' in app and "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata game-mode contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

def claim(pid,rank='normal',snak='value'):
 return {'rank':rank,'mainsnak':{'snaktype':snak,'datavalue':{'value':{'id':pid}}}}

def record(qid):
 if qid=='Q274897':
  return {'labels':{'en':{'value':'Portal'}},'claims':{'P404':[claim('Q208850'),claim('Q6895044'),claim('Q999999','deprecated'),claim('Q000','normal')]}}
 if qid=='Q208850': return {'labels':{'en':{'value':'Single-player'}},'descriptions':{'en':{'value':'video game mode'}}}
 if qid=='Q6895044': return {'labels':{'en':{'value':'Multiplayer'}}}
 return {'labels':{'en':{'value':qid}}}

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
    else:
     route.abort();return
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',route_wikidata)
   def route_query(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0]
    assert 'wdt:P404 wd:Q208850' in query and 'wdt:P31 wd:Q7889' in query and 'LIMIT 100' in query,query
    rows=[{'game':{'value':'http://www.wikidata.org/entity/Q1001'},'gameLabel':{'value':'Portal'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Half-Life'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Half-Life duplicate'}},{'game':{'value':'http://www.wikidata.org/entity/Q1003'}}]
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':['game','gameLabel']},'results':{'bindings':rows}}))
   page.route('https://query.wikidata.org/**',route_query)
   page.goto(url+'#catalog',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   panel=page.locator('#wikidataReleasePanel');expect(panel).to_be_visible();expect(panel).to_contain_text('Single-player');expect(panel).to_contain_text('Multiplayer');expect(panel).not_to_contain_text('Q999999');expect(panel).to_contain_text('Game modes listed')
   panel.get_by_role('link',name='Single-player · browse linked games ↗').click()
   expect(page.locator('#wikidataGameModePage')).to_contain_text('Linked game records')
   expect(page.locator('#wikidataGameModeGames')).to_contain_text('Portal');expect(page.locator('#wikidataGameModeGames')).to_contain_text('Half-Life');expect(page.locator('#wikidataGameModeGames').locator('article')).to_have_count(3)
   expect(page.locator('#wikidataGameModeGames')).to_contain_text('Q1003')
   page.locator('#wikidataGameModeGames button[data-detail="wikidata:Q1003"]').click();expect(page.locator('#detail')).to_be_visible();expect(page.locator('#detailBody h2')).to_have_text('Q1003')
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   expect(page.locator('#wikidataGameModePage')).to_contain_text('not online availability, compatibility')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   assert page.locator('#wikidataGameModeGames').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),f'cards overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]=={'id':'old-shelf','name':'Old Shelf','items':['local-legacy']},stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataReleasePanel')).to_have_count(0)
   assert not errors,errors
   context.close()
 finally:
  browser.close();server.shutdown()
print('PASS: P404 game modes, direct-mode game query, de-duplication, source notes, local collection safety, and responsive detail/browse pages at 320/390/768px')
