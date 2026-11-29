"""Cross-source title lookup stays transparent, distinct and responsive."""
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
with sync_playwright() as p:
 browser=p.chromium.launch()
 errors=[]
 for width in (320,390,768):
  context=browser.new_context(viewport={'width':width,'height':850},is_mobile=width<600,has_touch=width<600)
  page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(url+'#catalog',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#app') && document.querySelector('#app').children.length>0")
  page.evaluate("""() => {
    local.push(
      {id:'identity-world-variant',title:'v77-cross-index-probe',source:'wikidata',category:'Video game',url:'https://example.test/world/v77-cross-index-probe',tags:[]},
      {id:'identity-ifdb-variant',title:'V77 CROSS INDEX PROBE',source:'ifdb',category:'Interactive fiction',url:'https://example.test/ifdb/v77-cross-index-probe',tags:[]},
      {id:'identity-same-source',title:'V77 Cross Index Probe',source:'steam',category:'Another Steam result',url:'https://example.test/steam/duplicate',tags:[]},
      {id:'identity-not-same-title',title:'V77 Cross Index Probe II',source:'mame',category:'Arcade',url:'https://example.test/mame/v77-cross-index-probe-2',tags:[]},
      {id:'identity-unsafe-link',title:'V77 Cross Index Probe',source:'archive',category:'Software',url:'http://example.test/insecure',tags:[]}
    );
    detail({id:'identity-focus',title:'V77 Cross Index Probe',source:'steam',category:'Imported game',url:'https://example.test/local/v77-cross-index-probe',tags:[]});
  }""")
  expect(page.locator('#detail .sourceIdentity')).to_be_visible()
  expect(page.locator('#detail .sourceIdentityItem')).to_have_count(2)
  expect(page.locator('#detail .sourceIdentity')).to_contain_text('Exact normalized-title matches')
  expect(page.locator('#detail .sourceIdentity')).to_contain_text('does not prove the same game')
  expect(page.locator('#detail .sourceIdentity')).to_contain_text('Wikidata video games')
  expect(page.locator('#detail .sourceIdentity')).to_contain_text('ifdb')
  expect(page.locator('#detail .sourceIdentity')).not_to_contain_text('V77 Cross Index Probe II')
  expect(page.locator('#detail .sourceIdentity')).not_to_contain_text('Another Steam result')
  expect(page.locator('#detail .sourceIdentity')).not_to_contain_text('insecure')
  page.locator('#detail .sourceIdentityItem [data-detail="identity-world-variant"]').click()
  expect(page.locator('#detail h2')).to_have_text('v77-cross-index-probe')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'page overflows at {width}px'
  expect(page.locator('#detail .sourceIdentityItem').first.get_by_role('button',name='Inspect record')).to_be_visible()
  context.close()
 assert not errors,errors
 browser.close()
server.shutdown()
print('PASS: normalized cross-source matches, same-source and near-title exclusions, safe links, inspect action and 320/390/768px layouts; no JS errors')
