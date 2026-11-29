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
 b=p.chromium.launch(); page=b.new_page(viewport={'width':390,'height':844}); errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(url+'#world',wait_until='domcontentloaded')
 page.wait_for_function('!!document.querySelector("#worldSort option[value=newest]")')
 q=page.get_by_role('searchbox',name='Beginning of title'); q.fill('Su-'); page.get_by_role('button',name='Find titles').click()
 deck=page.locator('#worldDeck'); expect(deck.get_by_role('heading',name='Su-27 Flanker',exact=True)).to_be_visible(); expect(deck.get_by_role('heading',name=re.compile('Squadron Commander'))).to_be_visible()
 titles=lambda:[x.inner_text() for x in deck.locator('.issue-story h2').all()]
 assert titles()[0]=='Su-27 Flanker',titles()
 page.get_by_label('Sort loaded catalog results').select_option('newest'); assert titles()[0].startswith('Su-27 Flanker: Squadron Commander'),titles()
 expect(page.locator('#worldCount')).to_contain_text('sorted by source year, newest first')
 page.get_by_label('Sort loaded catalog results').select_option('oldest'); assert titles()[0]=='Su-27 Flanker',titles()
 page.get_by_label('Sort loaded catalog results').select_option('source'); assert titles()[0]=='Su-27 Flanker',titles()
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844}); page.wait_for_timeout(30)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,page.evaluate('document.documentElement.scrollWidth'))
 assert not errors,errors
 print('PASS: live-style Su- title search, newest/oldest/source order switching, truthful sort status and 320/390/768px layouts')
 b.close(); server.shutdown()
