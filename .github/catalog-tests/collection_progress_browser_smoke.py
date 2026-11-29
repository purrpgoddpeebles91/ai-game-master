"""Regression and responsive checks for local collection progress summaries and filters."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, sys, threading
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = sys.argv[1] if len(sys.argv) > 1 else f'http://127.0.0.1:{server.server_port}/'
entries = [
    {'id':f'local:https://example.test/{slug}','title':title,'url':f'https://example.test/{slug}','source':'local','category':'Game','tags':['indie'],'playStatus':status}
    for slug,title,status in [('want','First Steps','want'),('playing','Midway','playing'),('finished','Credits','finished'),('paused','On Hold','paused')]
]
shelf = {entry['id']:entry for entry in entries}
collection = {'id':'shelf-test','name':'Progress shelf','items':[entry['id'] for entry in entries]}
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (320,390,768):
        context=browser.new_context(viewport={'width':width,'height':844},is_mobile=width<600,has_touch=width<600)
        page=context.new_page();errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.add_init_script(f"localStorage.setItem('agm:shelf', {json.dumps(json.dumps(shelf))}); localStorage.setItem('agm:collections', {json.dumps(json.dumps([collection]))});")
        page.goto(url+'#collections/shelf-test',wait_until='domcontentloaded')
        page.wait_for_selector('#collectionStatusFilter')
        if width==390: page.screenshot(path=str(root/'collection-progress-preview.png'),full_page=True)
        summary=page.locator('.collectionProgress')
        expect(summary).to_contain_text('1')
        expect(page.locator('#collectionResultCount')).to_have_text('4 of 4 listings')
        expect(page.locator('.collectionItems .tile')).to_have_count(4)
        control=page.get_by_role('combobox',name='Filter collection by status')
        for status,title in [('playing','Midway'),('finished','Credits'),('paused','On Hold'),('want','First Steps')]:
            control.select_option(status)
            expect(page.locator('#collectionResultCount')).to_have_text('1 of 4 listings')
            expect(page.locator('.collectionItems .tile')).to_have_count(1)
            expect(page.locator('.collectionItems')).to_contain_text(title)
        control.select_option('all')
        expect(page.locator('.collectionItems .tile')).to_have_count(4)
        if width<600: assert page.locator('.collectionItems').evaluate('(el)=>getComputedStyle(el).gridTemplateColumns.split(' ').length')==1, f'collection cards should be one column at {width}px'
        page.goto(url+'#collections',wait_until='domcontentloaded')
        expect(page.locator('.collectionCard')).to_contain_text('1 in progress')
        expect(page.locator('.collectionCard')).to_contain_text('1 completed')
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'), f'horizontal overflow at {width}px'
        after=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
        assert {k:v['playStatus'] for k,v in after['shelf'].items()}=={e['id']:e['playStatus'] for e in entries}
        assert after['collections'][0]['items']==collection['items']
        assert not errors, errors
        context.close()
    browser.close()
server.shutdown()
print('Collection progress summary, four filters, local-data preservation and 320/390/768px layout passed.')
