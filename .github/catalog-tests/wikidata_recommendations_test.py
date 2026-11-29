"""Source-aware shared-genre discovery and tracker safety at mobile/tablet widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); html=(root/'index.html').read_text(); style=(root/'style.css').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'only direct Wikidata video-game genre claims drive the feature': "?game wdt:P31 wd:Q7889; wdt:P136 ?genre" in app and 'wikidataGameRecommendationsQuery' in app,
 'query excludes the opened game and is capped': 'FILTER(?game != wd:${qid})' in app and 'LIMIT 50' in app,
 'recommendations use distinct shared-genre counts and rank them at the source': 'COUNT(DISTINCT ?genre)' in app and 'GROUP_CONCAT(DISTINCT STR(?genre)' in app and 'ORDER BY DESC(?sharedCount)' in app,
 'suggestions preserve source labels, stable Wikidata IDs and CC0 metadata': "provider:'Wikidata · CC0'" in app and "license:'CC0 metadata'" in app and 'url:`https://www.wikidata.org/wiki/${id}`' in app,
 'detail panel describes source coverage, editorial limits and untranslated-title fallback': 'metadata overlap, not an editorial recommendation or compatibility claim' in app and 'Wikidata genre tags can be incomplete' in app and 'English title unavailable; showing Wikidata ID' in app,
 'source queries remain linked and failed lookups can retry': "Open the full Wikidata query" in app and 'data-wikidata-recommendations-retry' in app and "'wikidataRecommendationsRetry' in d" in app,
 'suggested records are resolvable without altering private collection data': 'wikidataRecommendationEntries.find(e=>e.id===id)' in app and 'wikidataRecommendationEntries=result.games' in app,
 'new shell version refreshes app and style': 'style.css?v=106' in html and 'app.js?v=106' in html and "register('sw.js?v=106'" in pwa and "const CACHE='agm-shell-v106'" in sw,
 'responsive regression is wired into deployment CI': 'wikidata_recommendations_test.py' in workflow,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'shared-genre discovery contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600,service_workers='block')
   context.add_init_script("""localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'My saved game',source:'local',category:'Game',provider:'My imports',url:'https://example.org/saved-game'}}));localStorage.setItem('agm:local',JSON.stringify([{id:'imported-legacy',title:'My imported record',source:'local',category:'Game',provider:'My imports',url:'https://example.org/imported'}]));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Favorites',items:['local-legacy']}]));""")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def mock_wikidata(route):
    req=route.request;parsed=urlparse(req.url);qs=parse_qs(parsed.query);payload={}
    if parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbsearchentities':
     payload={'search':[{'id':'Q744038','label':'role-playing video game','description':'video game genre'}]}
    elif parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbgetentities':
     ids=qs.get('ids',[''])[0].split('|');entities={}
     for qid in ids:
      if qid=='Q744038': entities[qid]={'labels':{'en':{'value':'role-playing video game'}},'descriptions':{'en':{'value':'video game genre'}},'claims':{'P31':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q659563'}}}}]}}
      elif qid=='Q4115': entities[qid]={'labels':{'en':{'value':'action game genre'}}}
      elif qid=='Q900': entities[qid]={'labels':{'en':{'value':'Example RPG'}},'descriptions':{'en':{'value':'an example role-playing game'}}}
      elif qid=='Q901': entities[qid]={'labels':{'en':{'value':'Example related RPG'}}}
      elif qid=='Q902': entities[qid]={'labels':{'en':{'value':'Loosely related game'}}}
      else: entities[qid]={'labels':{'en':{'value':qid}}}
     payload={'entities':entities}
    elif 'Special:EntityData/' in parsed.path:
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json')
     claims={'P136':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q744038'}}}},{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q4115'}}}}]} if qid=='Q900' else {}
     payload={'entities':{qid:{'labels':{'en':{'value':'Example RPG'}},'claims':claims}}}
    else:return route.continue_()
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   def mock_query(route):
    query=parse_qs(urlparse(route.request.url).query).get('query',[''])[0]
    if 'FILTER(?game != wd:Q900)' in query:
     bindings=[
      {'game':{'value':'http://www.wikidata.org/entity/Q901'},'gameLabel':{'value':'Example related RPG'},'sharedCount':{'value':'2','datatype':'http://www.w3.org/2001/XMLSchema#integer'},'sharedGenreIds':{'value':'http://www.wikidata.org/entity/Q744038,http://www.wikidata.org/entity/Q4115'}},
      {'game':{'value':'http://www.wikidata.org/entity/Q902'},'gameLabel':{'value':'Loosely related game'},'sharedCount':{'value':'1','datatype':'http://www.w3.org/2001/XMLSchema#integer'},'sharedGenreIds':{'value':'http://www.wikidata.org/entity/Q744038'}},
     ]
    else:
     bindings=[{'game':{'value':'http://www.wikidata.org/entity/Q900'},'gameLabel':{'value':'Example RPG'}}]
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':['game','gameLabel','sharedCount','sharedGenreIds']},'results':{'bindings':bindings}}))
   page.route('https://www.wikidata.org/**',mock_wikidata);page.route('https://query.wikidata.org/**',mock_query)
   page.goto(url+'#genres',wait_until='domcontentloaded')
   page.get_by_role('searchbox',name='Video game genre').fill('role-playing')
   page.get_by_role('button',name='Search genres').click()
   page.get_by_role('button',name='Browse linked games').click()
   page.locator('#wikidataGenreGames').get_by_role('button',name='Example RPG').click()
   expect(page.locator('#detail')).to_have_js_property('open',True)
   panel=page.locator('#wikidataRecommendationsContent')
   expect(panel).to_contain_text('Example related RPG')
   expect(panel).to_contain_text('Shares 2 listed genre links')
   expect(panel).to_contain_text('action game genre')
   assert panel.locator('button[data-detail]').count()==2, 'unique candidates should be grouped and current game excluded'
   expect(panel.locator('button[data-detail]').nth(0)).to_have_attribute('data-detail','wikidata:Q901')
   expect(panel.locator('button[data-detail]').nth(1)).to_have_attribute('data-detail','wikidata:Q902')
   expect(panel).to_contain_text('not an editorial recommendation')
   expect(panel).to_contain_text('Open the full Wikidata query')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px in detail'
   panel.get_by_role('button',name='Example related RPG').click()
   expect(page.locator('#detail')).to_have_js_property('open',True)
   expect(page.locator('#detailBody h2')).to_have_text('Example related RPG')
   saved=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),local:JSON.parse(localStorage.getItem('agm:local')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in saved['shelf'] and saved['local'][0]['id']=='imported-legacy',saved
   assert saved['collections'][0]['items']==['local-legacy'],saved
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px after opening related game'
   context.close()
  assert not errors,errors
 finally:
  browser.close();server.shutdown()
print('PASS: shared-genre query grouping, ranking, source links, exclusion of current game, details, local-library safety and 320/390/768px layouts')
