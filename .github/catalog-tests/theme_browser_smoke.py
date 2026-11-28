"""Check the cross-section masthead and thumb navigation at phone and desktop widths."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import sys
from playwright.sync_api import sync_playwright, expect
root = Path(__file__).resolve().parents[2]
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
url = sys.argv[1] if len(sys.argv) > 1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (375, 820, 1440):
        page = browser.new_page(viewport={'width':width,'height':812}, is_mobile=width<950, has_touch=width<950)
        page.goto(url, wait_until='domcontentloaded')
        nav=page.get_by_role('navigation',name='Main navigation')
        expect(nav.get_by_role('link',name='Feed',exact=True)).to_have_attribute('aria-current','page')
        if width<950:
            assert nav.evaluate('e => Math.abs(e.getBoundingClientRect().bottom - innerHeight) < 3')
        for section, heading in [('Library','library'),('Discover','discover'),('Sources','source'),('Browser','browser'),('RetroArch','retroarch')]:
            nav.locator('summary').click()
            nav.get_by_role('link',name=section,exact=True).click()
            assert not nav.locator('details').evaluate('e => e.open')
            assert page.locator('#app h1').first.is_visible()
        nav.locator('summary').click()
        page.keyboard.press('Escape')
        assert not nav.locator('details').evaluate('e => e.open')
        for label in ('Arcade', 'World catalog', 'Backlog', 'Feed'):
            link=nav.get_by_role('link',name=label,exact=label!='Backlog')
            link.click()
            expect(link).to_have_attribute('aria-current','page')
            if label == 'World catalog':
                expect(page.locator('#worldSummary')).to_contain_text('searchable game records')
                assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width==375 and len(sys.argv)>2:
            page.screenshot(path=sys.argv[2])
        page.close()
    print('PASS: mobile dock and desktop navigation at 375, 820 and 1440 px; section drawer and keyboard dismissal; all primary routes')
