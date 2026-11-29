"""Wikidata game-detail company references are scoped, safe and responsive."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json
import threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

def fixture(route):
 parsed=urlparse(route.request.url)
 if parsed.path.endswith('/Special:EntityData/Q274897.json'):
  payload={'entities':{'Q274897':{'claims':{
   'P178':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193559'}}}}],
   'P123':[{'rank':'normal','mainsnak':{'snaktype':'value','datavalue':{'value':{'id':'Q193559'}}}}]
  }}}}
 elif parsed.path.endswith('/w/api.php'):
  ids=parse_qs(parsed.query).get('ids',[''])[0].split('|')
  payload={'entities':{qid:{'labels':{'en':{'value':'Valve Corporation'}}} for qid in ids if qid}}
 else:
  route.abort();return
 route.fulfill(status=200,content_type='application/json',body=json.dumps(payload),headers={'access-control-allow-origin':'*'})

with sync_playwright() as p:
 browser=p.chromium.launch()
 errors=[]
 for width in (320,390,768):
  context=browser.new_context(viewport={'width':width,'height':850},is_mobile=width<600,has_touch=width<600)
  page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
  requests=[]
  def route_handler(route):
   requests.append(route.request.url);fixture(route)
  page.route('https://www.wikidata.org/**',route_handler)
  page.goto(url+'#catalog',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#app') && document.querySelector('#app').children.length>0")
  page.evaluate("""() => detail({id:'wikidata-Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})""")
  panel=page.locator('#wikidataPeoplePanel')
  expect(panel).to_be_visible()
  expect(panel).to_contain_text('OPEN ENTITY REFERENCES · WIKIDATA CC0')
  expect(panel).to_contain_text('Valve Corporation')
  expect(panel.locator('a')).to_have_count(2)
  expect(panel.locator('a').first).to_have_attribute('href','https://www.wikidata.org/wiki/Q193559')
  assert len(requests)==2,requests
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflows at {width}px'
  assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflows at {width}px'
  # Other catalogs and arbitrary local records never trigger the entity panel.
  page.evaluate("detail({id:'local-record',title:'Local game',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.test/local',tags:[]})")
  expect(page.locator('#wikidataPeoplePanel')).to_have_count(0)
  assert len(requests)==2,requests
  context.close()
 assert not errors,errors
 browser.close()
server.shutdown()
print('PASS: CC0 developer/publisher labels link to exact Wikidata entities; only eligible QID records fetch; mobile detail has no overflow or JS errors')
