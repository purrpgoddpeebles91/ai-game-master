"""Local saved discovery searches: persistence, portable merge, safety, no implicit queries."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,tempfile
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT));Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
f={'platform':{'id':'Q188642','label':'Game Boy Advance'},'genre':None,'developer':None,'publisher':None,'from':'2001','to':'2005'}
r={'name':'GBA discoveries','filters':f}
def archive(rows):return {'schema':'probygames-saved-searches','version':1,'searches':rows}
with sync_playwright() as p:
 browser=p.chromium.launch()
 try:
  for width in (320,390,768,1440):
   context=browser.new_context(viewport={'width':width,'height':1000});page=context.new_page();errors=[];network=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def deny(route):network.append(route.request.url);route.fulfill(status=503,body='Unexpected query')
   page.route('https://query.wikidata.org/**',deny);page.route('https://www.wikidata.org/**',deny)
   page.goto(url+'#advanced/platform=Q188642&platformLabel=Game+Boy+Advance&from=2001&to=2005')
   expect(page.locator('#savedSearches')).to_be_visible();page.evaluate("localStorage.setItem('agm:shelf',JSON.stringify({legacy:{id:'legacy',title:'Keep'}}));localStorage.setItem('agm:collections','[{\"name\":\"Keep\",\"items\":[\"legacy\"]}]')")
   page.locator('#savedSearchSave').click();expect(page.locator('#savedSearchStatus')).to_contain_text('name first')
   page.locator('#savedSearchName').fill(r['name']);page.locator('#savedSearchSave').click();expect(page.locator('.savedSearchCard')).to_have_count(1)
   expect(page.locator('#savedSearchCount')).to_have_text('1 / 24')
   page.locator('#savedSearchName').fill('Duplicate');page.locator('#savedSearchSave').click();expect(page.locator('#savedSearchStatus')).to_contain_text('already saved')
   page.locator('[data-search-name]').click();page.locator('[aria-label="New saved search name"]').fill('<img src=x onerror=alert(1)>');page.locator('[data-search-rename]').click();expect(page.locator('.savedSearchCard h3')).to_have_text('<img src=x onerror=alert(1)>');assert page.locator('.savedSearchCard img').count()==0
   page.locator('[data-search-link]').click();link=page.locator('#savedSearchLink').input_value();assert 'platform=Q188642' in link and 'img' not in link and 'legacy' not in link
   with page.expect_download() as info:page.locator('#savedSearchExport').click()
   download=info.value;data=json.loads(Path(download.path()).read_text());assert data['schema']=='probygames-saved-searches' and len(data['searches'])==1 and 'legacy' not in json.dumps(data)
   page.reload();expect(page.locator('.savedSearchCard')).to_have_count(1)
   page.locator('#advancedReset').click();page.locator('[data-search-restore]').click();expect(page.locator('#advancedSelected-platform')).to_contain_text('Q188642');expect(page.locator('#advancedFrom')).to_have_value('2001');expect(page.locator('#advancedStatus')).to_contain_text('nothing has been queried');assert not network,network
   file=page.locator('#savedSearchImport')
   second={'name':'Other handheld','filters':{**f,'platform':{'id':'Q941818','label':'Nintendo DS'}}}
   file.set_input_files({'name':'searches.json','mimeType':'application/json','buffer':json.dumps(archive([r,second])).encode()});expect(page.locator('#savedSearchStatus')).to_contain_text('1 searches imported; 1 duplicate');expect(page.locator('.savedSearchCard')).to_have_count(2)
   before=page.evaluate("localStorage.getItem('agm:saved-searches')")
   file.set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':json.dumps(archive([{'name':'Bad','filters':{**f,'platform':{'id':'Q1} UNION','label':'bad'}}}])).encode()});expect(page.locator('#savedSearchStatus')).to_contain_text('Invalid saved entity');assert page.evaluate("localStorage.getItem('agm:saved-searches')")==before
   file.set_input_files({'name':'oversize.json','mimeType':'application/json','buffer':b' '*100001});expect(page.locator('#savedSearchStatus')).to_contain_text('under 100 KB');assert page.evaluate("localStorage.getItem('agm:saved-searches')")==before
   page.locator('[data-search-remove]').last.click();expect(page.locator('.savedSearchCard')).to_have_count(1)
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:shelf')).legacy.title")=='Keep';assert page.evaluate("JSON.parse(localStorage.getItem('agm:collections'))[0].items[0]")=='legacy'
   if width in (390,1440):page.screenshot(path=str(Path(tempfile.gettempdir())/f'proby-v111-{width}.png'),full_page=True)
   # Corrupt storage and write failures must not silently replace existing data.
   page.evaluate("localStorage.setItem('agm:saved-searches','broken')");page.reload();expect(page.locator('#savedSearchStatus')).to_contain_text('Existing data has not been changed');page.locator('#savedSearchName').fill('Do not overwrite');page.locator('#savedSearchSave').click();assert page.evaluate("localStorage.getItem('agm:saved-searches')")=='broken'
   page.evaluate("localStorage.removeItem('agm:saved-searches')");page.reload();page.evaluate("()=>{Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError')}}");page.locator('#savedSearchName').fill('Blocked');page.locator('#savedSearchSave').click();expect(page.locator('#savedSearchStatus')).to_contain_text('could not save');expect(page.locator('.savedSearchCard')).to_have_count(0)
   assert not errors,errors;context.close()
  # Capacity rejection is atomic; cross-tab updates refresh without querying.
  context=browser.new_context();page=context.new_page();page.goto(url+'#advanced/from=2001');rows=[{'name':str(i),'filters':{**f,'from':str(1000+i),'to':''}} for i in range(24)];page.evaluate('(rows)=>localStorage.setItem("agm:saved-searches",JSON.stringify(rows))',rows);page.reload();expect(page.locator('.savedSearchCard')).to_have_count(24);page.locator('#savedSearchName').fill('Full');page.locator('#savedSearchSave').click();expect(page.locator('#savedSearchStatus')).to_contain_text('24 saved');assert len(page.evaluate('JSON.parse(localStorage.getItem("agm:saved-searches"))'))==24
  tab=context.new_page();tab.goto(url+'#advanced/from=2001');tab.locator('[data-search-remove]').first.click();expect(page.locator('.savedSearchCard')).to_have_count(23)
  context.close()
  print('PASS: named filter saves, no auto-query, restore, rename/escaping, remove, reload, filter-only links, export/import merge+dedup, malformed/oversize atomic rejection, storage failure protection, capacity, cross-tab refresh, untouched library/collections, 320/390/768/1440px')
 finally:browser.close();server.shutdown()
