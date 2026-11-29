from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, re
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[2]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True); page=c.new_page()
 paths=[]; errors=[]
 page.on('request',lambda r:paths.append(r.url)); page.on('pageerror',lambda e:errors.append(str(e)))
 page.add_init_script('''
  const originalFetch=window.fetch;let stripped=false;
  window.fetch=async function(input,init){const response=await originalFetch(input,init);const url=new URL(typeof input==='string'?input:input.url,location.href);if(!stripped&&url.pathname.endsWith('/catalog/world-2026-10-30/index.json')){stripped=true;const data=await response.clone().json();delete data.platformCounts;return new Response(JSON.stringify(data),{status:response.status,headers:{'content-type':'application/json'}})}return response}
 ''')
 page.goto(url+'#world',wait_until='domcontentloaded'); page.evaluate('navigator.serviceWorker.ready.then(()=>true)'); page.wait_for_function('!!navigator.serviceWorker.controller')
 expect(page.locator('#worldSummary')).to_contain_text(re.compile(r'[\d,]+ searchable game records'))
 platform=page.locator('#worldSearch select'); platform.select_option(label='Nintendo Entertainment System')
 expect(page.locator('#worldCount')).to_have_text('Wikidata platform records · showing 18')
 assert 'isn’t available right now' not in page.locator('#worldCount').inner_text()
 more=page.get_by_role('button',name='Load more')
 for _ in range(25):
  if 'showing 432' in page.locator('#worldCount').inner_text(): break
  expect(more).to_be_visible(); expect(more).to_be_enabled(); more.click()
  page.wait_for_function("!document.querySelector('#worldMore').disabled || document.querySelector('#worldMore').hidden")
 expect(page.locator('#worldCount')).to_contain_text('showing 432')
 assert any('/Q172742/0000.json' in x for x in paths) and any('/Q172742/0001.json' in x for x in paths), paths
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844})
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,page.evaluate('document.documentElement.scrollWidth'))
 assert not errors, errors
 print('PASS: stale index lacking platformCounts falls back to shows 432 records after two 400-record pages, no page errors, mobile widths 320/390/768 fit.')
 c.close();b.close();server.shutdown()
