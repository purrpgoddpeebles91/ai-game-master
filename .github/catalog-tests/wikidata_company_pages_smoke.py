"""Responsive browser test for linked Wikidata company gameographies."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import json,threading,re
from playwright.sync_api import sync_playwright,expect

root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def fixture(route):
 parsed=urlparse(route.request.url)
 if parsed.netloc=='query.wikidata.org':
  query=parse_qs(parsed.query).get('query',[''])[0]
  for prop in ('P178','P123','P57','P86','P162','P287','P58'):
   assert f'wdt:{prop} wd:Q193559' in query,query
  offset=int(re.search(r'OFFSET (\d+)',query).group(1))
  rows=[
   {'game':{'value':'http://www.wikidata.org/entity/Q999'},'gameLabel':{'value':'Example Adventure'},'role':{'value':'Developer'}},
   {'game':{'value':'http://www.wikidata.org/entity/Q998'},'gameLabel':{'value':'Side Quest'},'role':{'value':'Publisher'}},
   {'game':{'value':'http://www.wikidata.org/entity/Q999'},'gameLabel':{'value':'Example Adventure'},'role':{'value':'Director'}}
  ]
  if offset==0:
   rows += [{'game':{'value':f'http://www.wikidata.org/entity/Q{1000+i}'},'gameLabel':{'value':f'Catalog Game {i:02d}'},'role':{'value':'Developer'}} for i in range(47)]
  elif offset==50:
   rows=[
    {'game':{'value':'http://www.wikidata.org/entity/Q999'},'gameLabel':{'value':'Example Adventure'},'role':{'value':'Publisher'}},
    {'game':{'value':'http://www.wikidata.org/entity/Q999'},'gameLabel':{'value':'Example Adventure'},'role':{'value':'Composer'}},
    {'game':{'value':'http://www.wikidata.org/entity/Q2000'},'gameLabel':{'value':'Later Catalog Game'},'role':{'value':'Publisher'}}
   ]
  else: rows=[]
  payload={'results':{'bindings':rows}}
 elif parsed.path.endswith('/Special:EntityData/Q193559.json'):
  payload={'entities':{'Q193559':{'labels':{'en':{'value':'Valve Corporation'}},'descriptions':{'en':{'value':'American video game developer and publisher'}},'claims':{}}}}
 elif parsed.path.endswith('/Special:EntityData/Q999.json') or parsed.path.endswith('/Special:EntityData/Q2000.json'):
  qid='Q2000' if parsed.path.endswith('Q2000.json') else 'Q999'
  title='Later Catalog Game' if qid=='Q2000' else 'Example Adventure'
  payload={'entities':{qid:{'labels':{'en':{'value':title}},'claims':{
   'P178':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193559'}}}}],
   'P123':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193559'}}}}],
   'P57':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193559'}}}}],
   'P86':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193560'}}}}]
  }}}}
 elif parsed.path.endswith('/w/api.php'):
  payload={'entities':{'Q193559':{'labels':{'en':{'value':'Valve Corporation'}}},'Q193560':{'labels':{'en':{'value':'Example Composer'}}}}}
 else:
  route.abort();return
 route.fulfill(status=200,content_type='application/json',body=json.dumps(payload),headers={'access-control-allow-origin':'*'})
with sync_playwright() as p:
 browser=p.chromium.launch()
 errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600)
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   page.route('https://www.wikidata.org/**',fixture);page.route('https://query.wikidata.org/**',fixture)
   page.goto(url+'#entity/Q193559',wait_until='domcontentloaded')
   expect(page.locator('#wikidataEntityContent')).to_contain_text('Valve Corporation')
   expect(page.locator('#wikidataEntityContent')).to_contain_text('Example Adventure')
   expect(page.locator('#wikidataEntityContent')).to_contain_text('Side Quest')
   expect(page.locator('#wikidataEntityContent')).to_contain_text('successive batches of up to 50 matching credit rows')
   assert page.locator('#wikidataEntityGames article.tile').filter(has=page.locator('[data-detail="wikidata-Q999"]')).count()==1,'duplicate claim rows should collapse to one game card'
   assert page.locator('#wikidataEntityGames [data-detail^="wikidata-Q"]').count()==49,'first batch should deduplicate claim rows into 49 games'
   expect(page.locator('#wikidataEntityMore')).to_be_visible()
   page.locator('#wikidataEntityMore').click()
   expect(page.locator('#wikidataEntityGames [data-detail="wikidata-Q2000"]')).to_be_visible()
   expect(page.locator('#wikidataEntityMore')).to_be_hidden()
   expect(page.locator('#wikidataEntityMoreStatus')).to_contain_text('50 unique games from 53 matching credit rows')
   expect(page.locator('#wikidataEntityGames article.tile').filter(has=page.locator('[data-detail="wikidata-Q999"]'))).to_contain_text('composer')
   page.locator('#wikidataEntityGames [data-detail="wikidata-Q2000"]').click()
   expect(page.locator('#wikidataPeoplePanel')).to_be_visible()
   expect(page.locator('#wikidataPeoplePanel')).to_contain_text('Valve Corporation')
   page.keyboard.press("Escape")
   q999=page.locator('#wikidataEntityGames article.tile').filter(has=page.locator('[data-detail="wikidata-Q999"]'))
   expect(q999).to_be_visible()
   q999.locator('[data-detail="wikidata-Q999"]').click()
   expect(page.locator('#detailBody')).to_contain_text('developer and director and publisher')
   expect(page.locator('#wikidataPeoplePanel')).to_contain_text('Director')
   expect(page.locator('#wikidataPeoplePanel')).to_contain_text('Composer')
   page.keyboard.press("Escape")
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflows at {width}px'
   # A linked entity result can be saved using the existing library format.
   page.locator('#wikidataEntityGames [data-save="wikidata-Q999"]').click()
   saved=page.evaluate("JSON.parse(localStorage.getItem('agm:shelf')||'{}')['wikidata-Q999']")
   assert saved and saved['title']=='Example Adventure' and saved['provider']=='Wikidata · CC0',saved
   page.locator('#wikidataEntityGames [data-detail="wikidata-Q999"]').click()
   panel=page.locator('#wikidataPeoplePanel')
   expect(panel).to_be_visible();expect(panel).to_contain_text('Valve Corporation')
   expect(panel.locator('a[href="#entity/Q193559"]')).to_have_count(3)
   expect(panel.locator('a[href="#entity/Q193560"]')).to_have_count(1)
   expect(panel.locator('a[href="https://www.wikidata.org/wiki/Q193559"]')).to_have_count(3)
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflows at {width}px'
   page.locator('#wikidataPeoplePanel a[href="#entity/Q193559"]').first.click()
   expect(page.locator('#wikidataEntityContent')).to_contain_text('Valve Corporation')
   context.close()
  assert not errors,errors
 finally:
  browser.close();server.shutdown()
print('PASS: entity gameography paginates 50-row batches, merges developer/director/publisher roles, preserves source-aware save/detail actions, and fits 320/390/768px without JS errors')
