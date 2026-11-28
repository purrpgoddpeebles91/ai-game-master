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
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    if len(sys.argv)==1:
        c.route('**/catalog/refresh-status.json',lambda route:route.fulfill(json={'lastRun':'2026-11-28T18:00:00Z','trigger':'workflow_dispatch','lastAutomaticRun':'2026-11-28T17:00:00Z','sources':{'feeds':'partial','wikidata':'checked','fantasy':'checked','java':'retained','fiction':'checked','opengamedb':'checked'}}))
    page=c.new_page()
    page.goto(url+'#world/all',wait_until='domcontentloaded')
    page.locator('#worldRefresh summary').click()
    report=page.locator('#worldRefreshReport'); expect(report).to_contain_text('Last available report:')
    expect(report).to_contain_text('Steam and Console & PC update when OpenGameDB')
    if len(sys.argv)==1:
        expect(report).to_contain_text('18:00 UTC (manual)')
        expect(report).to_contain_text('Last recorded automatic run: 2026-11-28 17:00 UTC')
        expect(report).to_contain_text('Release feeds: check incomplete')
        expect(report).to_contain_text('Java mobile: check failed; prior data kept')
    expect(report).to_contain_text('Steam and Console & PC: checked for updates')
    print(report.inner_text())
