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
 page.locator('#worldSearch select').select_option(label='Nintendo Entertainment System'); expect(deck.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 pick=deck.locator('article').filter(has=page.get_by_role('heading',name='Super Mario Bros.',exact=True)).first; pick.locator('select').select_option('want')
 expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
 page.goto(url+'#magazine'); page.get_by_role('button', name='My shelf').click(); expect(page.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 page.goto(url+'#world'); query=page.get_by_role('searchbox',name='Beginning of title'); query.fill('zzzzznoexistent'); query.press('Enter'); expect(page.locator('#worldCount')).to_have_text('No matching titles in this catalog.')
 c.set_offline(True); page.reload(wait_until='domcontentloaded'); expect(page.locator('#worldSummary')).to_contain_text(re.compile(r'[\d,]+ searchable game records')); query.fill('Super Mario');query.press('Enter');expect(deck.get_by_role('heading',name='Super Mario Bros.',exact=True).first).to_be_visible()
 assert not errors, errors
 print('PASS: catalog summary, one lazy download, load more, Nintendo platform filter, tracker persistence, empty state and cached offline lookup')
