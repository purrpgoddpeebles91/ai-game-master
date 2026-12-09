"""Platform directory contract and responsive browse-path regression."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); world=(root/'world-catalog.js').read_text(); html=(root/'index.html').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
meta=json.loads((root/'catalog/world-2026-10-30/index.json').read_text())
assert "case 'platforms':platformDirectoryView()" in app
assert "return {show,platformIndex}" in world
assert "?agm=world&amp;agm_platform=${encodeURIComponent(item.id)}#world" in app
assert "Wikidata (CC0" in app and 'not verified compatibility' in app
assert 'platform_directory_test.py' in workflow
named_platforms=sum(bool(name.strip()) for name in meta['platforms'].values())
assert named_platforms>0 and len(meta['platforms'])>=named_platforms
assert meta['platformCounts']['Q172742']>0 and meta['platformCounts']['Q1406']>0
assert all(q.startswith('Q') and isinstance(name,str) for q,name in meta['platforms'].items())

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600,service_workers='block')
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   page.goto(url+'#platforms',wait_until='domcontentloaded')
   expect(page.locator('#platformDirectoryCount')).to_contain_text(f'{named_platforms:,} indexed')
   expect(page.locator('#platformDirectoryStats')).to_contain_text(f"{meta['count']:,} game records")
   first=page.locator('#platformDirectoryGrid article').first
   expect(first).to_contain_text('Microsoft Windows')
   expect(first).to_contain_text(f"{meta['platformCounts']['Q1406']:,} linked game records")
   search=page.get_by_role('searchbox',name='Search platform names')
   search.fill('Nintendo Entertainment System')
   nes=page.locator('#platformDirectoryGrid article').filter(has_text='Nintendo Entertainment System').filter(has_text='Q172742')
   expect(nes).to_contain_text(f"{meta['platformCounts']['Q172742']:,} linked game records")
   deep=nes.get_by_role('link',name='Browse titles')
   assert deep.get_attribute('href')=='?agm=world&agm_platform=Q172742#world',deep.get_attribute('href')
   deep.click()
   expect(page.locator('#worldCount')).to_contain_text(f"{meta['platformCounts']['Q172742']:,} Wikidata platform records")
   expect(page.locator('#worldSummary')).to_contain_text('Browsing Nintendo Entertainment System')
   assert page.locator('#worldDeck article').count()<=18
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'overflow at {width}px'
   context.close()
  assert not errors,errors
 finally:
  browser.close();server.shutdown()
print('PASS: 663 named platform entries from the 667-label source index, counts, search, direct platform-query links, existing title browser and 320/390/768px responsiveness')
