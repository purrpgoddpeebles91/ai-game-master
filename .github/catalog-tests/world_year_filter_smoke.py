from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, sys, re
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
class QuietHandler(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def handle_error(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch()
 c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 page=c.new_page(); errors=[]; paths=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:paths.append(r.url))
 page.goto(url+'#world',wait_until='domcontentloaded')
 query=page.get_by_role('searchbox',name='Beginning of title')
 year_from=page.get_by_role('spinbutton',name='Release year from')
 year_to=page.get_by_role('spinbutton',name='Release year to')
 expect(page.locator('.world-year-note')).to_contain_text('undated records are left out')
 expect(page.locator('.world-year-note')).to_contain_text('not the entire platform catalog')
 query.fill('Su-'); page.get_by_role('button',name='Find titles').click()
 deck=page.locator('#worldDeck')
 expect(deck.get_by_role('heading',name='Su-27 Flanker',exact=True)).to_be_visible()
 expect(deck.get_by_role('heading',name="Su-27 Flanker: Squadron Commander's Edition",exact=True)).to_be_visible()
 title_reads=len([x for x in paths if '/world-2026-10-30/titles/' in x])
 year_from.fill('1995'); year_to.fill('1995')
 expect(deck.get_by_role('heading',name='Su-27 Flanker',exact=True)).to_be_visible()
 expect(deck.get_by_role('heading',name="Su-27 Flanker: Squadron Commander's Edition",exact=True)).to_have_count(0)
 expect(page.locator('#worldCount')).to_contain_text('records with source-reported years in range')
 assert len([x for x in paths if '/world-2026-10-30/titles/' in x])==title_reads, paths
 year_from.fill('1997'); year_to.fill('1995')
 expect(page.locator('#worldCount')).to_have_text('Choose a starting year no later than the ending year.')
 year_from.fill(''); year_to.fill('')
 expect(deck.get_by_role('heading',name="Su-27 Flanker: Squadron Commander's Edition",exact=True)).to_be_visible()
 query.fill(''); page.locator('#worldSearch select[name=platform]').select_option(label='Nintendo Entertainment System')
 expect(page.locator('#worldCount')).to_contain_text('1,213 Wikidata platform records')
 year_from.fill('1991'); year_to.fill('1991')
 expect(page.locator('#worldCount')).to_contain_text('year matches among 400 loaded')
 for kicker in deck.locator('.issue-story .issue-kicker').all_text_contents(): assert re.search(r'\b1991(?:[-/]|\b)',kicker),kicker
 assert deck.locator('article').count()<=18
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844}); page.wait_for_timeout(60)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,page.evaluate('document.documentElement.scrollWidth'))
 # An active year filter must not strand platform browsing when this shard has fewer than 18 matches.
 for _ in range(40):
  if any('/platforms/Q172742/0001.json' in x for x in paths): break
  if page.get_by_role('button',name='Load more').is_visible(): page.get_by_role('button',name='Load more').click()
  else: break
 assert any(x.endswith('/platforms/Q172742/0001.json') for x in paths),paths
 assert not errors,errors
 print('PASS: source-year filtering, unknown-date exclusion, inverted-range feedback, loaded-page count, continued platform paging, no extra title fetches, and 320/390/768px overflow checks')
 page.goto('about:blank'); b.close(); server.shutdown(); server.server_close()
