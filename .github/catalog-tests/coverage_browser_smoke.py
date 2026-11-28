from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading, sys
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def handle_error(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 browser=p.chromium.launch()
 errors=[]
 for width in (320,390,768):
  context=browser.new_context(viewport={'width':width,'height':850},is_mobile=width<600,has_touch=width<600)
  page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(url+'#sources/coverage',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelectorAll('.coverageCard').length===8 && document.querySelector('#coverageStatusTitle').textContent.includes('Selected-source refresh')")
  expect(page.locator('main')).to_contain_text('Source coverage')
  expect(page.locator('#coverageRefreshNote')).to_contain_text('no automatic run recorded')
  expect(page.locator('#coverageLog')).to_contain_text('retained recent records')
  expected=json.loads((root/'catalog/world-2026-10-30/index.json').read_text())['count']
  expect(page.locator('.coverageCard[data-coverage="world"] strong')).to_have_text(f'{expected:,}')
  page.locator('.coverageCard[data-coverage="j2me"]').click()
  expect(page.locator('#coverageDetail h2')).to_have_text('Libretro J2ME')
  expect(page.locator('#coverageDetail')).to_contain_text('CC BY-SA 4.0')
  expect(page.locator('#coverageDetail a[href="#world/j2me"]')).to_be_visible()
  overflow=page.evaluate("({w:innerWidth,doc:document.documentElement.scrollWidth,main:document.querySelector('#app').scrollWidth})")
  assert overflow['doc']<=width+1 and overflow['main']<=width+1,(width,overflow)
  context.close()
 assert not errors,errors
 browser.close()
print('PASS: source dashboard counts/status, source details and shelf navigation at 320, 390 and 768px; no JS errors or horizontal overflow')
server.shutdown()
