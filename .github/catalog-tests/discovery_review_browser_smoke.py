"""Mobile smoke for the private review queue in New finds and backup roundtrip."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, sys, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/'
log=json.loads((root/'catalog/discovery-log.json').read_text())
assert len(log['entries'])>0
source_ids={row['id'] for row in log['entries']}
with sync_playwright() as p:
 browser=p.chromium.launch()
 context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 page=context.new_page(); errors=[]
 page.on('pageerror',lambda error:errors.append(str(error)))
 page.goto(url+'#new',wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#newFindReview') && document.querySelector('#newFindGrid [data-review-find]')")
 card=page.locator('#newFindGrid .tile').first
 title=card.locator('.tileTitle').inner_text()
 rid=card.locator('[data-review-find]').get_attribute('data-review-find')
 raw=rid.removeprefix('new-find:')
 assert raw in source_ids,(rid,raw)
 card.locator('[data-review-find]').click()
 expect(page.locator('#newFindGrid [data-review-find]').first).to_have_text('Reviewed ✓')
 expect(page.locator('#toast')).to_contain_text('Marked reviewed on this device')
 saved=page.evaluate("JSON.parse(localStorage.getItem('agm:discoveryReviewed'))")
 assert rid in saved
 page.reload(wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#newFindGrid [data-review-find]')")
 page.locator('#newFindReview').select_option('unreviewed')
 expect(page.locator('#newFindGrid')).not_to_contain_text(title)
 expect(page.locator('#newFindCount')).to_contain_text('unreviewed')
 page.locator('#newFindReview').select_option('reviewed')
 expect(page.locator('#newFindGrid')).to_contain_text(title)
 page.locator('#newFindGrid [data-review-find]').first.click()
 expect(page.locator('#newFindGrid')).not_to_contain_text(title)
 page.locator('#newFindReview').select_option('all')
 expect(page.locator('#newFindGrid')).to_contain_text(title)
 # Mark it again so the backup roundtrip contains a reviewed item.
 page.locator(f"#newFindGrid [data-review-find=\"{rid}\"]").click()
 assert json.loads((root/'catalog/discovery-log.json').read_text())==log,'review action must not modify selected-source log'

 # The full library backup carries review marks; restoring it after clearing local data restores them.
 page.goto(url+'#backlog',wait_until='domcontentloaded')
 with page.expect_download() as download_info:
  page.get_by_role('button',name='Backup library + shelves + log').click()
 payload=Path(download_info.value.path()).read_bytes()
 backup=json.loads(payload)
 assert backup['schema']=='ai-game-master-collections' and backup['version']==1
 assert rid in backup['reviewedFindIds']
 page.evaluate('localStorage.clear()')
 page.reload(wait_until='domcontentloaded')
 page.wait_for_selector('#restoreCollections')
 page.locator('#restoreCollections').set_input_files({'name':'review-queue-backup.json','mimeType':'application/json','buffer':payload})
 expect(page.locator('#toast')).to_contain_text('Restored')
 assert rid in page.evaluate("JSON.parse(localStorage.getItem('agm:discoveryReviewed'))")
 page.goto(url+'#new',wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#newFindGrid [data-review-find]')")
 page.locator('#newFindReview').select_option('reviewed')
 expect(page.locator('#newFindGrid')).to_contain_text(title)
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'page overflows at {width}px'
  assert page.locator('#newFindReview').evaluate('(e)=>e.getBoundingClientRect().width>0')
 assert not errors,errors
 context.close();browser.close()
server.shutdown()
print('PASS: review/unreview, filtering, persistence, unchanged source log, full-library backup/restore and 320/390/768px layouts; no JS errors')
