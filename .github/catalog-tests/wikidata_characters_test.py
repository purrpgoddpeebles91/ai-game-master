"""Wikidata character discovery is direct, bounded, source-linked, and keeps local tracking intact."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text(); readme=(root/'README.md').read_text()
checks={
 'only Wikidata game details show bounded, non-deprecated P674 character references': "entityIds('P674').slice(0,12)" in app and "c.rank!=='deprecated'" in app and "c.mainsnak?.snaktype==='value'" in app and 'Characters listed' in app,
 'character names link to safe source-linked in-app browse pages': '#characters/${H(item.id)}' in app and 'wikidataExternal' in app and 'wikidataQid(value)' in app,
 'browse query follows direct P674 claims on video-game records, capped at 100': 'wdt:P674 wd:${qid}' in app and 'wdt:P31 wd:Q7889' in app and 'LIMIT 100' in app,
 'results are QID-validated, de-duplicated, linked, and clearly partial': 'wikidata-character:${id}' in app and 'seen.has(id)' in app and 'not an exhaustive appearance history' in app and 'may omit games or character claims' in app,
 'invalid routes and failed requests have safe recovery': "case 'characters':wikidataCharactersView(k);break" in app and 'data-wikidata-character-retry' in app and 'wikidataCharacterRetry' in app,
 'the feature states its scope and does not imply a complete appearance history': 'characters in narrative' in app and 'not a complete appearance list' in app and 'Wikidata · CC0' in app,
 'responsive card styling and updated shell cache are present': '.wikidataFactsGrid' in style and '@media(max-width:420px)' in style and 'app.js?v=110' in html and 'style.css?v=110' in html and 'pwa.js?v=110' in html and "register('sw.js?v=110'" in pwa and "const CACHE='agm-shell-v110'" in sw,
 'the responsive regression is part of deployment CI': 'wikidata_characters_test.py' in workflow,
 'release notes preserve licensing and feature limits': 'v107: browse games linked to listed characters' in readme and 'Wikidata CC0' in readme,
 'local collection backup format and restore behavior are untouched': 'function collectionBackup(){' in app and "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata character discovery contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

def claim(pid,rank='normal',snak='value'):
 return {'rank':rank,'mainsnak':{'snaktype':snak,'datavalue':{'value':{'id':pid}}}}

def record(qid):
 if qid=='Q274897':
  return {'labels':{'en':{'value':'Portal'}},'claims':{'P674':[claim('Q900001'),claim('Q900001'),claim('Q900002','deprecated'),claim('Q0'),claim('Q900003','normal','somevalue')]}}
 if qid=='Q900001': return {'labels':{'en':{'value':'Example Character'}},'descriptions':{'en':{'value':'fictional video-game character'}}}
 if qid=='Q900002': return {'labels':{'en':{'value':'Deprecated Character'}}}
 return {'labels':{'en':{'value':qid}}}

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[];queries=[]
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
   def route_query(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0];queries.append(query)
    assert 'wdt:P674 wd:Q900001' in query and 'wdt:P31 wd:Q7889' in query and 'LIMIT 100' in query,query
    rows=[{'game':{'value':'http://www.wikidata.org/entity/Q1001'},'gameLabel':{'value':'Portal'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Super Mario Bros.'}},{'game':{'value':'http://www.wikidata.org/entity/Q1002'},'gameLabel':{'value':'Duplicate entry'}},{'game':{'value':'http://www.wikidata.org/entity/Q1003'}}]
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':['game','gameLabel']},'results':{'bindings':rows}}))
   page.route('https://query.wikidata.org/**',route_query)
   page.goto(url+'#magazine',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   facts=page.locator('#wikidataReleasePanel');expect(facts).to_be_visible();expect(facts).to_contain_text('Example Character');expect(facts).not_to_contain_text('Deprecated Character');expect(facts).to_contain_text('Characters listed')
   facts.get_by_role('link',name='Example Character · browse linked games ↗').click()
   expect(page.locator('#wikidataCharacterPage')).to_contain_text('Games linked to this character')
   expect(page.locator('#wikidataCharacterPage')).to_contain_text('Open character on Wikidata')
   games=page.locator('#wikidataCharacterGames');expect(games).to_contain_text('Portal');expect(games).to_contain_text('Super Mario Bros.');expect(games.locator('article')).to_have_count(3);expect(games).to_contain_text('Q1003')
   games.locator('button[data-detail="wikidata-character:Q1003"]').click();expect(page.locator('#detail')).to_be_visible();expect(page.locator('#detailBody h2')).to_have_text('Q1003')
   expect(page.locator('#wikidataCharacterPage')).to_contain_text('not a complete appearance list')
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   assert games.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),f'cards overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]=={'id':'old-shelf','name':'Old Shelf','items':['local-legacy']},stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataReleasePanel')).to_have_count(0)
   assert not errors,errors
   context.close()
  page=browser.new_page();page.goto(url+'#characters/not-a-qid',wait_until='domcontentloaded');expect(page.locator('#app')).to_contain_text('Character not found')
 finally:
  browser.close();server.shutdown()
assert len(queries)==3,queries
print('PASS: direct P674/P31 filtering, malformed/deprecated exclusion, deduplication and ID fallback; collection preservation; responsive detail and browse at 320/390/768px; invalid-route guard')
