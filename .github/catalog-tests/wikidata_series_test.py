"""Source-linked Wikidata series discovery, game detail links and local-library regressions."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); html=(root/'index.html').read_text(); style=(root/'style.css').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'series browser is reachable from Browse': 'href="#series">Series &amp; franchises' in html and "case 'series':seriesView(k)" in app,
 'series search uses Wikidata entity search and validates identifiers': "action:'wbsearchentities'" in app and 'wikidataQid(row.id)' in app,
 'game membership query adds an earliest listed publication date without importing game files': 'wdt:P179' in app and 'wdt:P31 wd:Q7889' in app and 'wdt:P577' in app and 'MIN(?releaseDate)' in app and 'LIMIT 100' in app and 'not an exhaustive franchise catalogue' in app,
 'series records offer accessible title/year sorting, title search and year-based decade filters': 'Order series games' in app and 'Earliest listed year' in app and 'Publication period' in app and 'Year not listed' in app and 'wikidataSeriesPeriodOptions' in app and 'Search loaded titles' in app and 'wikidataSeriesTitleQuery' in app and 'if(ay&&!by)return -1' in app and 'Wikidata year: ${releaseYear}' in app,
 'results preserve Wikidata source and CC0 metadata label': "provider:'Wikidata · CC0'" in app and "license:'CC0 metadata'" in app and 'Open full query' in app,
 'game detail supports series-created Wikidata IDs and links back to series': "e.id.replace(/^wikidata(?::|-(?:series|genre):|-)/,'')" in app and 'data-wikidata-series-retry' in app and 'href="#series/${H(item.id)}"' in app,
 'series results do not mirror third-party media or datasets': 'does not copy third-party databases, artwork, videos or game files' in app and 'does not copy game artwork, videos or game files' in app,
 'series panel and search controls have small-screen layouts': '.wikidataGameSeries' in style and '.seriesSearchCard' in style and '@media(max-width:575px)' in style,
 'PWA assets use current cache generation': 'style.css?v=112' in html and 'app.js?v=112' in html and "register('sw.js?v=112'" in pwa and "const CACHE='agm-shell-v112'" in sw,
 'series search and decade filters keep mobile layouts': '.wikidataSeriesFilters' in style and '.wikidataSeriesSearch' in style and 'wikidataSeriesPeriod' in app and '@media(max-width:575px)' in style,
 'series smoke test is part of deployment CI': 'wikidata_series_test.py' in workflow,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata series contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
series_id='Q1046812'

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600,service_workers='block')
   context.add_init_script("""localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'My saved game',source:'local',category:'Game',provider:'My imports',url:'https://example.org/saved-game'}}));localStorage.setItem('agm:local',JSON.stringify([{id:'imported-legacy',title:'My imported record',source:'local',category:'Game',provider:'My imports',url:'https://example.org/imported'}]));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Favorites',items:['local-legacy']}]));""")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def mock_wikidata(route):
    req=route.request; parsed=__import__('urllib.parse',fromlist=['urlparse']).urlparse(req.url); qs=__import__('urllib.parse',fromlist=['parse_qs']).parse_qs(parsed.query)
    payload={}
    if parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbsearchentities':
     assert qs.get('search',[''])[0].lower()=='sonic'
     payload={'search':[{'id':series_id,'label':'Sonic the Hedgehog','description':'video game franchise'}]}
    elif parsed.path.endswith('/w/api.php') and qs.get('action',[''])[0]=='wbgetentities':
     ids=qs.get('ids',[''])[0].split('|');payload={'entities':{i:{'labels':{'en':{'value':'Sonic the Hedgehog'}},'descriptions':{'en':{'value':'video game franchise'}}} for i in ids}}
    elif 'Special:EntityData/' in parsed.path:
     qid=parsed.path.rsplit('/',1)[-1].removesuffix('.json')
     if qid==series_id:
      payload={'entities':{series_id:{'labels':{'en':{'value':'Sonic the Hedgehog'}},'descriptions':{'en':{'value':'video game franchise'}}}}}
     elif qid=='Q222':
      payload={'entities':{'Q222':{'claims':{'P179':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':series_id}}}}]}}}}
     else: payload={'entities':{qid:{'claims':{}}}}
    else:
     return route.continue_()
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   def mock_query(route):
    query=__import__('urllib.parse',fromlist=['parse_qs']).parse_qs(__import__('urllib.parse',fromlist=['urlparse']).urlparse(route.request.url).query).get('query',[''])[0]
    bindings=[]
    if 'wdt:P179' in query:
     for qid,label,year in [('Q222','Sonic the Hedgehog 2','+1992-01-01T00:00:00Z'),('Q223','Sonic the Hedgehog 3','+1991-01-01T00:00:00Z'),('Q224','Sonic the Hedgehog: Undated','')]:
      bindings.append({'game':{'value':f'http://www.wikidata.org/entity/{qid}'},'gameLabel':{'value':label},'earliestDate':{'value':year,'datatype':'http://www.w3.org/2001/XMLSchema#dateTime'} if year else {}})
    result={'head':{'vars':['game','gameLabel','earliestDate']},'results':{'bindings':bindings}}
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps(result))
   page.route('https://www.wikidata.org/**',mock_wikidata)
   page.route('https://query.wikidata.org/**',mock_query)
   page.goto(url+'#series',wait_until='domcontentloaded')
   expect(page.get_by_role('heading',name='Series & franchises')).to_be_visible()
   page.get_by_role('searchbox',name='Series or franchise name').fill('Sonic')
   page.get_by_role('button',name='Search series').click()
   expect(page.get_by_role('heading',name='Sonic the Hedgehog')).to_be_visible()
   page.get_by_role('button',name='Browse linked games').click()
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog 2')
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog 3')
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog: Undated')
   expect(page.locator('body')).to_contain_text('not an exhaustive franchise catalogue')
   assert page.locator('#wikidataSeriesGames article').count()==3
   assert page.locator('#wikidataSeriesGames article').nth(0).get_by_role('button',name='Sonic the Hedgehog 2').count()==1
   expect(page.locator('#wikidataSeriesGames article').filter(has_text='Sonic the Hedgehog 2')).to_contain_text('1992')
   search=page.get_by_role('searchbox',name='Search loaded titles')
   search.fill('sonic the hedgehog 3')
   assert page.locator('#wikidataSeriesGames article').count()==1
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog 3')
   expect(page.locator('#wikidataSeriesFilterStatus')).to_have_text('Showing 1 of 3 loaded records matching “sonic the hedgehog 3”.')
   page.get_by_label('Publication period').select_option('decade:1990')
   assert page.locator('#wikidataSeriesGames article').count()==1
   search.fill('')
   assert page.locator('#wikidataSeriesGames article').count()==2
   page.get_by_label('Publication period').select_option('all')
   page.get_by_label('Order series games').select_option('year')
   assert page.locator('#wikidataSeriesGames article').nth(0).get_by_role('button',name='Sonic the Hedgehog 3').count()==1
   assert page.locator('#wikidataSeriesGames article').nth(2).get_by_role('button',name='Sonic the Hedgehog: Undated').count()==1
   page.get_by_label('Publication period').select_option('decade:1990')
   assert page.locator('#wikidataSeriesGames article').count()==2
   expect(page.locator('#wikidataSeriesFilterStatus')).to_have_text('Showing 2 of 3 loaded records from the 1990s.')
   page.get_by_label('Publication period').select_option('unlisted')
   assert page.locator('#wikidataSeriesGames article').count()==1
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog: Undated')
   page.get_by_label('Publication period').select_option('all')
   assert page.locator('#wikidataSeriesGames article').count()==3
   page.get_by_label('Order series games').select_option('alpha')
   assert page.locator('#wikidataSeriesGames article').nth(0).get_by_role('button',name='Sonic the Hedgehog 2').count()==1
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px on series page'
   first=page.locator('#wikidataSeriesGames article').filter(has_text='Sonic the Hedgehog 2')
   first.get_by_role('button',name='+ Save').click()
   expect(first.get_by_role('button',name='Saved ✓')).to_be_visible()
   first.get_by_role('button',name='Sonic the Hedgehog 2').click()
   expect(page.locator('#detail')).to_have_js_property('open',True)
   expect(page.locator('#wikidataSeriesPanel')).to_be_visible()
   expect(page.locator('#wikidataSeriesContent')).to_contain_text('Sonic the Hedgehog · browse series')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px in detail'
   page.locator('#wikidataSeriesContent').get_by_role('link',name='Sonic the Hedgehog · browse series ↗').click()
   expect(page.locator('#detail')).to_have_js_property('open',False)
   expect(page.locator('#wikidataSeriesGames')).to_contain_text('Sonic the Hedgehog 2')
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),local:JSON.parse(localStorage.getItem('agm:local')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and 'wikidata-series:Q222' in stored['shelf'],stored['shelf'].keys()
   assert stored['local'][0]['id']=='imported-legacy',stored['local']
   assert stored['collections'][0]['id']=='old-shelf' and stored['collections'][0]['items']==['local-legacy'],stored['collections']
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px after series deep link'
   context.close()
  assert not errors,errors
 finally:
  browser.close();server.shutdown()
print('PASS: series title search with year filters, results, detail-to-series navigation and preservation of existing saved/imported/collection data at 320/390/768px')
