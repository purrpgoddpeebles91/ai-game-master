"""Source-verified Wikidata game genres, direct game links and tracker safety."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); html=(root/'index.html').read_text(); style=(root/'style.css').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'genre browser has an in-app Browse route': 'href="#genres">Game genres' in html and "case 'genres':genresView(k)" in app,
 'search validates entity type before presenting genres': "action:'wbsearchentities'" in app and "genreClaim" in app and "==='Q659563'" in app,
 'genre game query is source-linked, bounded and clearly incomplete': 'wdt:P136' in app and 'wdt:P31 wd:Q7889' in app and 'LIMIT 100' in app and 'not an exhaustive genre catalogue' in app,
 'genre results preserve Wikidata source labels and CC0 metadata': "provider:'Wikidata · CC0'" in app and "license:'CC0 metadata'" in app and 'Open full query' in app,
 'game details expose linked genres while preserving series links': 'getWikidataGameGenres' in app and 'data-wikidata-genre-retry' in app and 'href="#genres/${H(item.id)}"' in app and 'data-wikidata-series-retry' in app,
 'linked genre records use existing stable Wikidata game identifiers': "id:`wikidata:${id}`" in app and 'wikidataGenreEntries.find' in app,
 'records without English labels remain discoverable with an honest fallback': 'English title unavailable; showing Wikidata ID' in app and 'No English title or description is listed' in app,
 'metadata page explicitly avoids copying artwork, video and game files': 'does not copy third-party artwork, videos or game files' in app,
 'new cache generation invalidates old app shell': 'style.css?v=114' in html and 'app.js?v=114' in html and "register('sw.js?v=114'" in pwa and "const CACHE='agm-shell-v114'" in sw,
 'genre smoke test is part of deployment CI': 'wikidata_genre_test.py' in workflow,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata genre contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600,service_workers='block')
   context.add_init_script("""localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'My saved game',source:'local',category:'Game',provider:'My imports',url:'https://example.org/saved-game'}}));localStorage.setItem('agm:local',JSON.stringify([{id:'imported-legacy',title:'My imported record',source:'local',category:'Game',provider:'My imports',url:'https://example.org/imported'}]));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Favorites',items:['local-legacy']}]));""")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def mock_wikidata(route):
    req=route.request; parsed=urlparse(req.url); qs=parse_qs(parsed.query); payload={}
    if parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbsearchentities':
     assert qs.get('search',[''])[0].lower()=='role-playing'
     payload={'search':[{'id':'Q744038','label':'role-playing video game','description':'video game genre'},{'id':'Q900','label':'Example RPG','description':'video game'}]}
    elif parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbgetentities':
     ids=qs.get('ids',[''])[0].split('|');entities={}
     for qid in ids:
      if qid=='Q744038':
       entities[qid]={'labels':{'en':{'value':'role-playing video game'}},'descriptions':{'en':{'value':'video game genre'}},'claims':{'P31':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q659563'}}}}]}}
      elif qid=='Q900':
       entities[qid]={'labels':{'en':{'value':'Example RPG'}},'descriptions':{'en':{'value':'an example role-playing game'}}}
      elif qid=='Q901':
       entities[qid]={'descriptions':{'en':{'value':'a game with untranslated title'}}}
      elif qid=='Q902':
       entities[qid]={}
      else:
       entities[qid]={'labels':{'en':{'value':'Example RPG'}},'claims':{'P31':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q7889'}}}}]}}
     payload={'entities':entities}
    elif 'Special:EntityData/' in parsed.path:
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json')
     if qid=='Q744038':
      payload={'entities':{qid:{'labels':{'en':{'value':'role-playing video game'}},'descriptions':{'en':{'value':'video game genre'}}}}}
     elif qid=='Q900':
      payload={'entities':{qid:{'labels':{'en':{'value':'Example RPG'}},'claims':{'P136':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q744038'}}}}]}}}}
     else: payload={'entities':{qid:{'claims':{}}}}
    else: return route.continue_()
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   def mock_query(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0]
    bindings=[]
    if 'wdt:P136' in query:
     bindings=[{'game':{'value':'http://www.wikidata.org/entity/Q900'},'gameLabel':{'value':'Q900'}},{'game':{'value':'http://www.wikidata.org/entity/Q901'},'gameLabel':{'value':'Q901'}},{'game':{'value':'http://www.wikidata.org/entity/Q902'},'gameLabel':{'value':'Q902'}}]
    result={'head':{'vars':['game','gameLabel']},'results':{'bindings':bindings}}
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps(result))
   page.route('https://www.wikidata.org/**',mock_wikidata)
   page.route('https://query.wikidata.org/**',mock_query)
   page.goto(url+'#genres',wait_until='domcontentloaded')
   expect(page.get_by_role('heading',name='Game genres')).to_be_visible()
   page.get_by_role('searchbox',name='Video game genre').fill('role-playing')
   page.get_by_role('button',name='Search genres').click()
   expect(page.get_by_role('heading',name='role-playing video game')).to_be_visible()
   assert page.get_by_role('heading',name='Example RPG').count()==0,'non-genre game result must be filtered out'
   page.get_by_role('button',name='Browse linked games').click()
   expect(page.locator('#wikidataGenreGames')).to_contain_text('Example RPG')
   expect(page.locator('#wikidataGenreGames')).to_contain_text('Q901')
   expect(page.locator('#wikidataGenreGames article').filter(has_text='Q901')).to_contain_text('English title unavailable; showing Wikidata ID Q901.')
   expect(page.locator('#wikidataGenreGames article').filter(has_text='Q902')).to_contain_text('No English title or description is listed')
   assert page.locator('#wikidataGenreGames article').count()==3
   expect(page.locator('body')).to_contain_text('not an exhaustive genre catalogue')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px on genre view'
   card=page.locator('#wikidataGenreGames article').filter(has_text='Example RPG')
   card.get_by_role('button',name='+ Save').click()
   expect(card.get_by_role('button',name='Saved ✓')).to_be_visible()
   card.get_by_role('button',name='Example RPG').click()
   expect(page.locator('#detail')).to_have_js_property('open',True)
   expect(page.locator('#wikidataSeriesPanel')).to_be_visible()
   expect(page.locator('#wikidataGenreContent')).to_contain_text('role-playing video game · browse genre')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px in game detail'
   page.locator('#wikidataGenreContent').get_by_role('link',name='role-playing video game · browse genre ↗').click()
   expect(page.locator('#detail')).to_have_js_property('open',False)
   expect(page.locator('#wikidataGenreGames')).to_contain_text('Example RPG')
   expect(page.locator('#wikidataGenreGames')).to_contain_text('Q901')
   expect(page.locator('#wikidataGenreGames')).to_contain_text('Q902')
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),local:JSON.parse(localStorage.getItem('agm:local')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and 'wikidata:Q900' in stored['shelf'],stored['shelf'].keys()
   assert stored['local'][0]['id']=='imported-legacy',stored['local']
   assert stored['collections'][0]['id']=='old-shelf' and stored['collections'][0]['items']==['local-legacy'],stored['collections']
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px after genre deep link'
   context.close()
  assert not errors,errors
 finally:
  browser.close();server.shutdown()
print('PASS: type-validated genre search, linked games, details, save/deep-link flow, existing library preservation and 320/390/768px responsive layouts')
