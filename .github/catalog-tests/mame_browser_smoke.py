from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import sys
import threading
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = sys.argv[1] if len(sys.argv) > 1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser = p.chromium.launch()
    c = browser.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    page = c.new_page(); errors=[]
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url+'#world/mame', wait_until='domcontentloaded')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    expect(page.locator('#worldSummary')).to_contain_text('142,475 software entries across 811 MAME lists')
    box=page.get_by_role('searchbox', name='Beginning of title')
    def search(term): box.fill(term); box.press('Enter')
    search('Sonic the Hedgehog')
    platform=page.get_by_role('combobox',name='Platform')
    platform.select_option('megadriv')
    source=page.locator('#worldDeck a[href$="/hash/megadriv.xml"]')
    expect(source.first).to_be_visible(); assert source.count()>0
    page.locator('#worldDeck article select').first.select_option('want')
    expect(page.get_by_role('link',name='Backlog 1')).to_be_visible()
    c.set_offline(True); page.reload(wait_until='domcontentloaded')
    expect(page.locator('#worldSummary')).to_contain_text('142,475')
    platform.select_option('megadriv'); search('Sonic the Hedgehog'); expect(source.first).to_be_visible()
    c.set_offline(False); page.goto(url+'#world/all'); search('Sonic the Hedgehog')
    expect(page.locator('#worldBreakdown')).to_contain_text(re.compile(r'MAME software: [1-9][0-9,]*'))
    assert not errors,errors
    print('PASS: MAME list filter, source links, tracking, offline cached search and All shelves inclusion')
