from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, sys
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[2]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True); page=c.new_page()
 errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(url+'#world',wait_until='domcontentloaded')
 page.evaluate('navigator.serviceWorker.ready.then(()=>true)'); page.wait_for_function('!!navigator.serviceWorker.controller')
 page.get_by_role('link',name='Steam',exact=True).click()
 expect(page.locator('#worldSummary')).to_contain_text('35,222 Steam app listings')
 expect(page.get_by_role('combobox',name='Platform')).to_have_count(0)
 def search():
  q=page.get_by_role('searchbox',name='Beginning of title'); q.fill('Portal'); q.press('Enter');
  pick=page.locator('#worldDeck article').filter(has=page.get_by_role('heading',name='Portal',exact=True)).filter(has=page.locator('a[href="https://store.steampowered.com/app/400/"]'))
  expect(pick).to_be_visible();return pick
 pick=search(); expect(pick.get_by_role('link').first).to_have_attribute('href','https://store.steampowered.com/app/400/'); pick.locator('select').select_option('want'); expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
 c.set_offline(True);page.reload(wait_until='domcontentloaded');search()
 assert not errors,errors
 print('PASS: Steam route, count, title search, tracker save and offline cached lookup')
