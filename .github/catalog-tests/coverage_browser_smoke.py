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
  expect(page.get_by_role('link',name='Browse first-seen finds')).to_be_visible()
  page.get_by_role('link',name='Browse first-seen finds').click()
  page.wait_for_function("document.querySelector('#newFindCount')?.textContent.includes('matching ·')")
  log=json.loads((root/'catalog/discovery-log.json').read_text())
  expect(page.locator('#newFindCount')).to_contain_text(f"{len(log['entries'])} retained")
  newest=max(log['entries'],key=lambda row:row.get('firstSeen',''))
  expect(page.locator('#newFindGrid')).to_contain_text(newest['title'])
  provider=newest['provider']
  page.locator('#newFindSource').select_option(label=provider)
  expected_matches=sum(1 for row in log['entries'] if row['provider']==provider)
  expect(page.locator('#newFindCount')).to_contain_text(f"{expected_matches} matching")
  page.locator('#newFindQuery').fill(newest['title'])
  expect(page.locator('#newFindCount')).to_contain_text('1 matching')
  page.locator('.tileTitle').first.click()
  expect(page.locator('#detail')).to_contain_text('First seen in selected-source log')
  expect(page.locator('#detail')).to_contain_text(provider)
  page.locator('#detail [data-save]').click()
  expect(page.locator('#detail [data-save]')).to_have_attribute('aria-pressed','true')
  overflow=page.evaluate("({w:innerWidth,doc:document.documentElement.scrollWidth,main:document.querySelector('#app').scrollWidth})")
  assert overflow['doc']<=width+1 and overflow['main']<=width+1,(width,overflow)
  context.close()
 assert not errors,errors
 browser.close()
print('PASS: coverage dashboard plus searchable/filterable first-seen log, source-aware details and local save at 320/390/768px; no JS errors or horizontal overflow')
server.shutdown()
