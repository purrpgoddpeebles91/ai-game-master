from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading, sys
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser=p.chromium.launch()
    c=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    page=c.new_page()
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(url+'#world/all',wait_until='domcontentloaded')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    def search(page,value):
        box=page.get_by_role('searchbox',name='Beginning of title')
        box.fill(value); box.press('Enter')
    search(page,'Zork')
    breakdown=page.locator('#worldBreakdown')
    expect(breakdown).to_contain_text('Java mobile:')
    assert 'unavailable' not in breakdown.inner_text()
    for name in ['Wikidata','Interactive fiction','Steam','Fantasy consoles','Java mobile','Console & PC','MAME software']:
        assert name+':' in breakdown.inner_text()
    expect(page.locator('#worldCount')).to_contain_text('source matches')
    deck=page.locator('#worldDeck')
    assert deck.locator('article').count()>2
    deck.locator('article select').first.select_option('want')
    expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
    c.set_offline(True); page.reload(wait_until='domcontentloaded'); search(page,'Zork')
    expect(breakdown).to_contain_text('Java mobile:')
    assert 'unavailable' not in breakdown.inner_text()
    c2=browser.new_context(service_workers='block'); missing=c2.new_page()
    missing.route('**/catalog/opengamedb-steam/**',lambda r:r.abort())
    missing.goto(url+'#world/all',wait_until='domcontentloaded'); search(missing,'Zork')
    expect(missing.locator('#worldBreakdown')).to_contain_text('Steam: unavailable')
    expect(missing.locator('#worldCount')).to_contain_text('unavailable: Steam')
    assert missing.locator('#worldDeck article').count()>0
    search(missing,'zzzzzyy-impossible'); expect(missing.locator('#worldCount')).to_contain_text('No matches in the sources that loaded')
    assert not errors,errors
    print('PASS: cross-shelf search, source counts, local tracker, offline replay, partial failure, and empty state')
