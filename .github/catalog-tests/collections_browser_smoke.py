"""Mobile regression test for v68 session journal, collections, details, arcade and responsive UI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, struct, sys, threading
from xml.etree import ElementTree
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
manifest=json.loads((root/'manifest.webmanifest').read_text())
assert {i['sizes'] for i in manifest['icons']} >= {'192x192','512x512'}
for name,size in [('icon-192.png',192),('icon-512.png',512)]:
    data=(root/name).read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',data[16:24])==(size,size)
ElementTree.parse(root/'icon.svg')
url = sys.argv[1] if len(sys.argv) > 1 else f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    page = context.new_page(); errors=[]
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url+'#collections', wait_until='domcontentloaded')
    page.wait_for_function("document.querySelector('#collectionCreateForm') && document.querySelector('#app').innerText.includes('Collections')")
    expect(page.locator('main')).to_contain_text('Build personal shelves')
    page.get_by_label('MAKE A NEW SHELF').fill('Fantasy consoles')
    page.get_by_role('button', name='Create collection').click()
    expect(page.locator('main')).to_contain_text('1 shelves')

    # Search the existing loaded catalog and inspect a real source record.
    page.goto(url+'#catalog', wait_until='domcontentloaded')
    page.wait_for_function("document.querySelector('#catalogGrid .tile')")
    box=page.get_by_role('searchbox',name='Search library')
    box.fill('TIC-80')
    expect(page.locator('#catalogGrid .tile').first).to_be_visible()
    page.locator('#catalogGrid [data-detail]').first.click()
    dialog=page.locator('#detail')
    expect(dialog).to_be_visible()
    expect(dialog.locator('#detailBody')).to_contain_text('Source')
    expect(dialog.locator('#detailBody')).to_contain_text('Original listing')
    expect(dialog.locator('#detailBody')).to_contain_text('Source date')
    expect(dialog.locator('#detailBody')).to_contain_text('Last source check')
    expect(dialog.locator('#personalMetaForm')).to_contain_text('Your tags, for example cozy, puzzle')
    expect(dialog.locator('#personalMetaForm')).to_contain_text('separate from source tags')
    expect(dialog.locator('#detailBody')).to_contain_text('Related in the loaded catalog')
    # Save a private rating/note from the detail view; it also places the listing in backlog.
    dialog.locator('#personalRating').select_option('5')
    dialog.locator('#personalNote').fill('Loved the crisp pixel art and quick start.')
    dialog.locator('#personalTags').fill('Cozy, puzzle, short sessions, cozy')
    dialog.locator('#personalMetaForm button[type=submit]').click()
    expect(page.locator('#toast')).to_contain_text('Your rating, notes and recommendation tags are saved in this browser')
    saved_personal=page.evaluate("JSON.parse(localStorage.getItem('agm:shelf'))")
    entry=next(iter(saved_personal.values()))
    assert entry['personalRating']==5 and entry['personalNote']=='Loved the crisp pixel art and quick start.'
    assert entry['personalTags']==['cozy','puzzle','short sessions'], entry['personalTags']
    expect(dialog.locator('#personalRating')).to_have_value('5')
    expect(dialog.locator('#personalNote')).to_have_value('Loved the crisp pixel art and quick start.')
    expect(dialog.locator('#personalTags')).to_have_value('cozy, puzzle, short sessions')
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':844})
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'), f'detail tracking form overflows at {width}px'
        assert dialog.evaluate('(d)=>d.getBoundingClientRect().width<=innerWidth'), f'detail dialog wider than viewport at {width}px'
    page.set_viewport_size({'width':390,'height':844})
    # Assign to the personal shelf, and confirm local persistence.
    picker=dialog.locator('[data-collection-add]')
    expect(picker).to_be_visible()
    picker.select_option(label='Fantasy consoles')
    expect(page.locator('#toast')).to_contain_text('Added to Fantasy consoles')
    page.keyboard.press('Escape')
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    expect(page.locator('#backlogGrid .tile')).to_have_count(1)
    page.locator('[data-play-status]').select_option('playing')
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('[data-play-status]').first).to_have_value('playing')
    page.get_by_role('button', name='Log play session').click()
    page.locator('#sessionMinutes').fill('45')
    page.locator('#sessionNote').fill('Reached the next checkpoint')
    page.get_by_role('button', name='Save session').click()
    page.goto(url+'#play-log', wait_until='domcontentloaded')
    expect(page.locator('#sessionList .sessionEntry')).to_have_count(1)
    expect(page.locator('#sessionList')).to_contain_text('Reached the next checkpoint')
    expect(page.locator('#sessionList')).to_contain_text('45 min')
    # A sourced print listing uses the reading-specific status and journal label.
    page.goto(url+'#magazine', wait_until='domcontentloaded')
    page.get_by_role('button', name='Print & comics').click()
    page.wait_for_function("document.querySelectorAll('#issueDeck .issue').length > 0")
    publication=page.locator('#issueDeck .issue').first.locator('h2').inner_text()
    page.locator('#issueDeck select[data-issue-track]').first.select_option('want')
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    pub_card=page.locator('#backlogGrid .tile').filter(has_text=publication)
    expect(pub_card).to_have_count(1)
    expect(pub_card.locator('[data-play-status]')).to_contain_text('Want to read')
    pub_card.get_by_role('button', name='Log reading').click()
    page.locator('#sessionMinutes').fill('12')
    page.locator('#sessionNote').fill('Checked the issue index')
    page.get_by_role('button', name='Save session').click()
    page.goto(url+'#play-log', wait_until='domcontentloaded')
    expect(page.locator('#sessionList .sessionEntry')).to_have_count(2)
    pub_log=page.locator('#sessionList .sessionEntry').filter(has_text=publication)
    expect(pub_log).to_contain_text('READING')
    expect(pub_log).to_contain_text('12 min')
    page.goto(url+'#collections', wait_until='domcontentloaded')
    expect(page.locator('.collectionCard')).to_contain_text('Fantasy consoles')
    expect(page.locator('.collectionCard')).to_contain_text('1 listing')
    page.locator('.collectionCard').click()
    expect(page.locator('.collectionItems .tile')).to_have_count(1)
    expect(page.get_by_role('button', name='Export shelf list')).to_be_visible()
    expect(page.locator('.collectionHero')).to_contain_text('private ratings, notes, taste tags, play status and session log stay out')
    before_shelf=page.evaluate("JSON.stringify({shelf:localStorage.getItem('agm:shelf'),collections:localStorage.getItem('agm:collections'),sessions:localStorage.getItem('agm:sessions')})")
    with page.expect_download() as shelf_download_info:
        page.get_by_role('button', name='Export shelf list').click()
    shelf_export=json.loads(Path(shelf_download_info.value.path()).read_bytes())
    assert shelf_export['schema']=='ai-game-master-shelf' and shelf_export['version']==1
    assert shelf_export['collection']['name']=='Fantasy consoles' and len(shelf_export['entries'])==1
    exported=shelf_export['entries'][0]
    assert exported['title']=='TIC-80' and exported['url']==entry['url'] and exported['source']
    assert not any(key in exported for key in ('personalRating','personalNote','personalTags','playStatus','sessions'))
    after_shelf=page.evaluate("JSON.stringify({shelf:localStorage.getItem('agm:shelf'),collections:localStorage.getItem('agm:collections'),sessions:localStorage.getItem('agm:sessions')})")
    assert after_shelf==before_shelf
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':844})
        overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
        assert not overflow, f'collection detail horizontal overflow at {width}px: {page.evaluate("[document.documentElement.scrollWidth,window.innerWidth]")}'
    page.set_viewport_size({'width':390,'height':844})
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('.collectionItems .tile')).to_have_count(1)

    # A portable collection backup must retain the saved entry, status and shelf membership.
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    with page.expect_download() as download_info:
        page.get_by_role('button', name='Backup library + shelves + log').click()
    backup=download_info.value
    payload=Path(backup.path()).read_bytes()
    archive=json.loads(payload)
    assert archive['schema']=='ai-game-master-collections' and archive['version']==1
    assert archive['backlog'][0]['playStatus']=='playing'
    assert archive['backlog'][0]['personalRating']==5
    assert archive['backlog'][0]['personalNote']=='Loved the crisp pixel art and quick start.'
    assert archive['backlog'][0]['personalTags']==['cozy','puzzle','short sessions']
    assert archive['collections'][0]['items']==[archive['backlog'][0]['url']]
    assert len(archive['sessions'])==2
    assert any(s['title']=='TIC-80' and s['minutes']==45 and s['kind']=='play' for s in archive['sessions'])
    assert any(s['title']==publication and s['minutes']==12 and s['kind']=='reading' for s in archive['sessions'])
    page.evaluate('localStorage.clear()')
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    page.wait_for_selector('#restoreCollections')
    page.locator('#restoreCollections').set_input_files({'name':'library-backup.json','mimeType':'application/json','buffer':payload})
    expect(page.locator('#toast')).to_contain_text('Restored 1 shelves, 2 backlog entries and 2 sessions')
    restored_personal=page.evaluate("Object.values(JSON.parse(localStorage.getItem('agm:shelf'))).find(x=>x.title==='TIC-80')")
    assert restored_personal['personalRating']==5 and restored_personal['personalNote']=='Loved the crisp pixel art and quick start.'
    assert restored_personal['personalTags']==['cozy','puzzle','short sessions']
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    page.locator('#backlogGrid [data-detail]').filter(has_text='TIC-80').click()
    expect(page.locator('#personalRating')).to_have_value('5')
    expect(page.locator('#personalNote')).to_have_value('Loved the crisp pixel art and quick start.')
    expect(page.locator('#personalTags')).to_have_value('cozy, puzzle, short sessions')
    page.keyboard.press('Escape')
    page.goto(url+'#play-log', wait_until='domcontentloaded')
    expect(page.locator('#sessionList .sessionEntry')).to_have_count(2)
    expect(page.locator('#sessionList')).to_contain_text('Reached the next checkpoint')
    page.locator('[data-session-delete]').first.click()
    expect(page.locator('#sessionList .sessionEntry')).to_have_count(1)
    page.locator('[data-session-delete]').click()
    expect(page.locator('#sessionList')).to_contain_text('No sessions match yet')
    page.goto(url+'#collections', wait_until='domcontentloaded')
    expect(page.locator('.collectionCard')).to_contain_text('Fantasy consoles')
    page.locator('.collectionCard').click()
    expect(page.locator('.collectionItems .tile')).to_have_count(1)
    page.locator('[data-collection-remove]').click()
    expect(page.locator('main')).to_contain_text('This shelf is empty')
    # Pre-v68 version-1 backups have no session array; they still restore cleanly.
    legacy={k:v for k,v in archive.items() if k!='sessions'}
    page.evaluate('localStorage.clear()')
    page.goto(url+'#backlog', wait_until='domcontentloaded')
    page.locator('#restoreCollections').set_input_files({'name':'legacy-library-backup.json','mimeType':'application/json','buffer':json.dumps(legacy).encode()})
    expect(page.locator('#toast')).to_contain_text('Restored 1 shelves, 2 backlog entries and 0 sessions')
    page.goto(url+'#play-log', wait_until='domcontentloaded')
    expect(page.locator('#sessionList')).to_contain_text('No sessions match yet')

    # Arcade skin and the core wheel/plinko/gacha draw interactions remain functional.
    for machine, button in [('wheel','Spin the wheel'),('gacha','Turn the handle'),('plinko','Drop a chip')]:
        page.goto(url+f'#arcade/{machine}', wait_until='domcontentloaded')
        page.wait_for_selector(f'button[data-draw="{machine}"]')
        assert page.locator('nav.arcadeNav a').count()==23, 'expected 21 machines plus history and relay links'
        skin=page.locator('#arcadeSkin')
        assert skin.locator('option').count()==48, 'expected all 48 cabinet/screen skins'
        skin.select_option('pixel-8bit')
        expect(page.locator('.arena')).to_have_attribute('data-skin','pixel-8bit')
        expect(page.locator('.arena')).to_have_css('--skin-accent','#a9df68')
        page.get_by_role('button', name=button).click()
        expect(page.locator('#drawResults')).to_contain_text('Your pull', timeout=5000)
        expect(page.locator('#drawResults .tile').first).to_be_visible()
    # Fit mobile viewport without a horizontal page scroll.
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':844})
        page.goto(url+'#collections', wait_until='domcontentloaded')
        page.wait_for_selector('#collectionCreateForm')
        overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
        assert not overflow, f'horizontal overflow at {width}px: {page.evaluate("[document.documentElement.scrollWidth,window.innerWidth]")}'
        page.goto(url+'#play-log', wait_until='domcontentloaded')
        page.wait_for_selector('#sessionStats')
        overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
        assert not overflow, f'session log horizontal overflow at {width}px'
        page.goto(url+'#arcade/gacha', wait_until='domcontentloaded')
        page.wait_for_selector('button[data-draw=\"gacha\"]')
        overflow=page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
        assert not overflow, f'arcade horizontal overflow at {width}px: {page.evaluate("[document.documentElement.scrollWidth,window.innerWidth]")}' 
    assert not errors, errors
    print('PASS: responsive 320/390/768px collection + session log + arcade layouts; search/detail/related picks; private rating/note/tag persistence and backup/restore; backlog + collection backup/restore/session journal roundtrip/removal; all 21 machines and 48 skins; wheel/gacha/plinko draws; no JS errors')
    context.close(); browser.close(); server.shutdown()
