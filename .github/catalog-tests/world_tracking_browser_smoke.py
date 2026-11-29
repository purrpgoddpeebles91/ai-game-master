"""Mobile browser checks for the private loaded-catalog tracking filter."""
import os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
# Exercise the actual public-shelf flow using the same browser-only storage as the app.
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import re, threading
from playwright.sync_api import sync_playwright, expect
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    errors=[]; page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(url+'#world',wait_until='domcontentloaded')
    expect(page).to_have_title('ProbyGames — Game Database & Tracker')
    expect(page.locator('.brand')).to_contain_text('ProbyGames')
    for label in ('Discover','Database','Play','My games'):
        expect(page.get_by_role('link',name=re.compile(label))).to_be_visible()
    page.wait_for_function("!!document.querySelector('#worldTracking option[value=finished]') && document.querySelector('#worldSummary').textContent.includes('searchable game records')")
    query=page.get_by_role('searchbox',name='Beginning of title')
    query.fill('Su-'); page.get_by_role('button',name='Find titles').click()
    deck=page.locator('#worldDeck')
    expect(deck.locator('.issue')).to_have_count(2)
    expect(page.locator('#worldCount')).to_contain_text('2 matches')
    page.locator('#worldDeck select[data-issue-track]').first.select_option('want')
    page.get_by_label('Filter loaded results by my backlog').select_option('saved')
    expect(deck.locator('.issue')).to_have_count(1)
    expect(page.locator('#worldCount')).to_contain_text('1 in your backlog among 2 loaded results')
    page.get_by_label('Filter loaded results by my backlog').select_option('unsaved')
    expect(deck.locator('.issue')).to_have_count(1)
    expect(page.locator('#worldCount')).to_contain_text('1 not in your backlog among 2 loaded results')
    page.get_by_label('Filter loaded results by my backlog').select_option('playing')
    expect(deck.locator('.issue')).to_have_count(0)
    page.get_by_label('Filter loaded results by my backlog').select_option('saved')
    page.locator('#worldDeck select[data-issue-track]').first.select_option('playing')
    expect(deck.locator('.issue')).to_have_count(1)
    expect(page.locator('#worldCount')).to_contain_text('1 in your backlog among 2 loaded results')
    page.get_by_label('Filter loaded results by my backlog').select_option('playing')
    expect(deck.locator('.issue')).to_have_count(1)
    page.evaluate("location.hash='#backlog'")
    page.wait_for_selector('#backlogGrid [data-play-status]')
    page.locator('#backlogGrid [data-play-status]').first.select_option('finished')
    page.evaluate("location.hash='#world'")
    page.wait_for_selector('#worldTracking')
    query=page.get_by_role('searchbox',name='Beginning of title'); query.fill('Su-'); query.press('Enter')
    expect(page.locator('#worldDeck .issue')).to_have_count(2)
    page.get_by_label('Filter loaded results by my backlog').select_option('finished')
    expect(page.locator('#worldDeck .issue')).to_have_count(1)
    expect(page.locator('#worldCount')).to_contain_text('1 Completed / read among 2 loaded results')
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':844})
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),f'horizontal overflow at {width}px'
    # The rights-aware manual source entry remains visible and does not imply API import.
    page.goto(url+'#sources/moby',wait_until='domcontentloaded')
    expect(page.locator('h1')).to_have_text('MobyGames')
    expect(page.get_by_text('Manual search only.',exact=False)).to_be_visible()
    expect(page.get_by_role('link',name='Read MobyGames terms')).to_have_attribute('href','https://www.mobygames.com/info/terms/')
    assert not errors,errors
    browser.close(); server.shutdown()
print('PASS: live local catalog save, saved/unsaved/status filters, progress updates from both views, private search-link boundary and 320/390/768px layout')
