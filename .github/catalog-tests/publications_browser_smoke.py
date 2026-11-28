"""Responsive smoke test for Wikidata gaming-publication discovery and details."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (320, 390, 768):
        context = browser.new_context(viewport={'width': width, 'height': 900}, is_mobile=width < 600, has_touch=width < 600)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto(f'http://127.0.0.1:{server.server_port}/#magazine', wait_until='domcontentloaded')
        page.get_by_role('button', name='Print & comics').click()
        expect(page.locator('#issueCount')).to_contain_text('22 matches')
        expect(page.locator('#issueDeck .issue')).to_have_count(18)
        page.get_by_role('button', name='Details').first.click()
        expect(page.locator('#detail')).to_be_visible()
        expect(page.locator('#detailBody')).to_contain_text('Wikidata (CC0 metadata)')
        expect(page.locator('#detailBody')).to_contain_text('Gaming magazine')
        expect(page.locator('#detailBody')).to_contain_text('Source date')
        expect(page.locator('#detailBody a').filter(has_text='Original listing')).to_have_count(1)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'horizontal overflow at {width}px'
        assert not errors, f'JavaScript errors at {width}px: {errors}'
        print(f'PASS: {width}px publication discovery, 22 total, detail provenance, source link, no overflow/errors')
        context.close()
    browser.close()
server.shutdown()
