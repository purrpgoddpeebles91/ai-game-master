from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, sys, re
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
 page.get_by_role('link',name='Fantasy consoles',exact=True).click()
 expect(page.locator('#worldSummary')).to_contain_text(re.compile(r'[\d,]+ fantasy-console listings'))
 def search(label, prefix, href):
  platform=page.get_by_role('combobox',name='Platform'); platform.select_option(label)
  q=page.get_by_role('searchbox',name='Beginning of title'); q.fill(prefix); q.press('Enter')
  tile=page.locator('#worldDeck article').filter(has=page.locator(f'a[href="{href}"]'))
  expect(tile).to_be_visible(); return tile
 search('tic80','Pokey','https://tic80.com/play?cart=10')
 pick=search('pico8','Birds With Guns','https://www.lexaloffle.com/bbs/?pid=100000'); pick.locator('select').select_option('want')
 expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
 c.set_offline(True);page.reload(wait_until='domcontentloaded');search('pico8','Birds With Guns','https://www.lexaloffle.com/bbs/?pid=100000')
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Content overflows mobile viewport'
 assert not errors,errors
 print('PASS: Fantasy shelf, PICO-8 and TIC-80 filters and links, tracker save, and cached offline lookup')
