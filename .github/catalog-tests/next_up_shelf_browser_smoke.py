"""Browser regression and mobile smoke for Next up → local collection workflow."""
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
anchor={'id':'seed-anchor','source':'local','title':'Pocket fantasy console','category':'Test fixture','url':'https://example.test/seed-anchor','image':'','description':'Test-only local listing','tags':['qa-next-up-shelf','handheld'],'feeds':[],'playStatus':'playing'}
items=[
 {'id':'local:https://example.test/pico-a','source':'local','title':'Tiny Fantasy Builder','category':'Test fixture','url':'https://example.test/pico-a','image':'','description':'A test listing, not a real endorsement.','tags':['qa-next-up-shelf','pico-8'],'feeds':[]},
 {'id':'local:https://example.test/pico-b','source':'local','title':'Pocket Pixel Quest','category':'Test fixture','url':'https://example.test/pico-b','image':'','description':'A second test listing.','tags':['qa-next-up-shelf','handheld'],'feeds':[]},
 {'id':'local:https://example.test/unrelated','source':'local','title':'Unrelated Utility','category':'Tool','url':'https://example.test/unrelated','image':'','description':'Must not be recommended.','tags':['utilities'],'feeds':[]},
]
with sync_playwright() as p:
 browser=p.chromium.launch()
 context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 page=context.new_page(); errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto(url+'#next-up',wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#nextUpGrid') && document.querySelector('#nextUpCount')")
 page.evaluate("([anchor,items])=>{localStorage.setItem('agm:shelf',JSON.stringify({[anchor.id]:anchor}));localStorage.setItem('agm:local',JSON.stringify(items))}",[anchor,items])
 page.reload(wait_until='domcontentloaded')
 page.wait_for_function("document.querySelectorAll('.nextUpPick').length===2")
 expect(page.locator('#nextUpCount')).to_contain_text('2 picks')
 expect(page.locator('#nextUpShelfForm button')).to_contain_text('Save 2 visible picks to shelf')
 expect(page.locator('#nextUpGrid')).not_to_contain_text('Unrelated Utility')
 page.locator('#nextUpShelfName').fill('My fantasy shelf')
 page.locator('#nextUpShelfForm button').click()
 expect(page.locator('#toast')).to_contain_text('Created “My fantasy shelf” with 2 picks; 2 added to backlog')
 expect(page.locator('#savedCount')).to_have_text('3')
 expect(page.locator('#nextUpShelfAction a')).to_have_text('Open My fantasy shelf')
 saved=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
 assert set(saved['shelf'])=={'seed-anchor','local:https://example.test/pico-a','local:https://example.test/pico-b'}
 assert saved['collections'][0]['name']=='My fantasy shelf'
 assert set(saved['collections'][0]['items'])=={'local:https://example.test/pico-a','local:https://example.test/pico-b'}
 assert saved['shelf']['local:https://example.test/pico-a']['tags']==['qa-next-up-shelf','pico-8']
 page.locator('#nextUpShelfAction a').click()
 expect(page.locator('.collectionItems .tile')).to_have_count(2)
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844})
  page.evaluate("anchor=>localStorage.setItem('agm:shelf',JSON.stringify({[anchor.id]:anchor}))",anchor)
  page.goto(url+'#next-up',wait_until='domcontentloaded')
  page.reload(wait_until='domcontentloaded')
  page.wait_for_selector('#nextUpShelfForm')
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),f'horizontal overflow at {width}px'
 assert not errors,errors
 browser.close();server.shutdown()
print('Next up shortlist-to-shelf interaction, local persistence, source metadata preservation and 320/390/768px layout passed')
