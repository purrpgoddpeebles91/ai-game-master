"""Browser checks for private avoid-tags, exact matching, persistence and mobile layout."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
anchor={'id':'avoid-anchor','source':'local','title':'Avoid-tag anchor','category':'Test fixture','url':'https://example.test/avoid-anchor','image':'','description':'Test-only local listing','tags':['qa-avoid-tag','handheld'],'feeds':[],'playStatus':'playing','personalTags':['cozy']}
items=[
 {'id':'local:https://example.test/excluded','source':'local','title':'Exact avoid match','category':'Test fixture','url':'https://example.test/excluded','image':'','description':'Test-only listing','tags':['qa-avoid-tag','avoid-me'],'feeds':[]},
 {'id':'local:https://example.test/allowed','source':'local','title':'Allowed shared-tag match','category':'Test fixture','url':'https://example.test/allowed','image':'','description':'Test-only listing','tags':['qa-avoid-tag'],'feeds':[]},
]
with sync_playwright() as p:
 browser=p.chromium.launch()
 context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 page=context.new_page(); errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto(url+'#backlog',wait_until='domcontentloaded')
 page.wait_for_function("document.querySelector('#backlogGrid')")
 page.evaluate("([anchor,items])=>{localStorage.setItem('agm:shelf',JSON.stringify({[anchor.id]:anchor}));localStorage.setItem('agm:local',JSON.stringify(items))}",[anchor,items])
 page.reload(wait_until='domcontentloaded')
 page.wait_for_selector('button[data-detail="avoid-anchor"]')
 page.locator('button[data-detail="avoid-anchor"]').click()
 expect(page.locator('#detail')).to_have_attribute('open','')
 expect(page.locator('label[for="personalAvoidTags"]')).to_contain_text('Exact metadata-tag matches only')
 page.locator('#personalAvoidTags').fill('avoid-me, AVOID-ME, long sessions')
 page.locator('#personalMetaForm button[type="submit"]').click()
 expect(page.locator('#personalAvoidTags')).to_have_value('avoid-me, long sessions')
 saved=page.evaluate("JSON.parse(localStorage.getItem('agm:shelf'))['avoid-anchor']")
 assert saved['personalAvoidTags']==['avoid-me','long sessions']
 assert saved['tags']==['qa-avoid-tag','handheld'],'user preferences must not alter indexed source tags'
 page.evaluate("location.hash='#next-up'")
 page.wait_for_function("document.querySelector('#nextUpGrid') && document.querySelectorAll('.nextUpPick').length===1")
 expect(page.locator('#nextUpGrid')).to_contain_text('Allowed shared-tag match')
 expect(page.locator('#nextUpGrid')).not_to_contain_text('Exact avoid match')
 expect(page.locator('.avoidSummary')).to_have_text('Avoiding 2 exact tags')
 for width in (320,390,768):
  page.set_viewport_size({'width':width,'height':844})
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),f'horizontal overflow at {width}px'
 assert not errors,errors
 browser.close();server.shutdown()
print('Avoid-tag editing, normalization, local persistence, source-tag separation, exact exclusion and 320/390/768px layout passed')
