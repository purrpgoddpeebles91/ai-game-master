from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, sys, re, json
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[2]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True); page=c.new_page()
 errors=[]; paths=[]
 page.on('pageerror', lambda e:errors.append(str(e)))
 page.on('request',lambda r:paths.append(r.url))
 page.goto(url+'#world',wait_until='domcontentloaded'); page.evaluate('navigator.serviceWorker.ready.then(()=>true)'); page.wait_for_function('!!navigator.serviceWorker.controller');
 expect(page.locator('#worldSummary')).to_contain_text(re.compile(r'[\d,]+ searchable game records'))
 assert not [x for x in paths if '/world-2026-10-30/titles/' in x], paths
 query=page.get_by_role('searchbox',name='Beginning of title'); query.fill('Super Mario'); page.get_by_role('button',name='Find titles').click()
 deck=page.locator('#worldDeck'); expect(deck.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 unique={x for x in paths if '/world-2026-10-30/titles/' in x}; assert len(unique)==1,unique
 page.get_by_role('button',name='Load more').click(); assert deck.locator('.issue').count()>18
 platform=page.locator('#worldSearch select'); platform.select_option(label='Nintendo Entertainment System'); expect(deck.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 pick=deck.locator('article').filter(has=page.get_by_role('heading',name='Super Mario Bros.',exact=True)).first; pick.locator('select').select_option('want')
 query.fill(''); platform.select_option(label='All linked platforms'); platform.select_option(label='Nintendo Entertainment System')
 expect(page.locator('#worldCount')).to_contain_text('1,213 Wikidata platform records · showing')
 expect(page.locator('#worldSummary')).to_contain_text('Browsing Nintendo Entertainment System by source-recorded date')
 assert 1<=deck.locator('article').count()<=18
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844}); page.wait_for_timeout(50)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,page.evaluate('document.documentElement.scrollWidth'))
 page.set_viewport_size({'width':390,'height':844})
 for _ in range(30):
  if any('/Q172742/0001.json' in x for x in paths): break
  page.get_by_role('button',name='Load more').click()
 expect(page.locator('#worldCount')).to_contain_text('showing 432')
 platform_paths={x for x in paths if '/world-2026-10-30/platforms/' in x}
 assert len(platform_paths)==2,platform_paths
 assert any(x.endswith('/Q172742/0000.json') for x in platform_paths),platform_paths
 assert any(x.endswith('/Q172742/0001.json') for x in platform_paths),platform_paths
 expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
 page.goto(url+'#magazine'); page.get_by_role('button', name='My shelf').click(); expect(page.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 page.goto(url+'#world'); query=page.get_by_role('searchbox',name='Beginning of title'); query.fill('zzzzznoexistent'); query.press('Enter'); expect(page.locator('#worldCount')).to_have_text('No matching titles in this catalog.')
 c.set_offline(True); page.reload(wait_until='domcontentloaded'); expect(page.locator('#worldSummary')).to_contain_text(re.compile(r'[\d,]+ searchable game records')); query.fill('Super Mario');query.press('Enter');expect(deck.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible(); query.fill(''); platform.select_option(label='Nintendo Entertainment System'); expect(page.locator('#worldCount')).to_contain_text('1,213 Wikidata platform records')
 assert not errors, errors
 print('PASS: catalog summary, lazy title lookup, Nintendo title filter and paged platform browse, tracker persistence, empty state and cached offline lookup')
