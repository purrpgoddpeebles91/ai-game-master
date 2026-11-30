"""Chronological advanced discovery uses query-wide MIN dates and date/ID keyset cursors."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import parse_qs,urlparse
import threading,json,tempfile
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT));threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch()
 for width in (320,390,768,1440):
  c=b.new_context(viewport={'width':width,'height':1000});page=c.new_page();queries=[];errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  def sparql(route):
   q=parse_qs(urlparse(route.request.url).query)['query'][0];queries.append(q)
   rows=[{'game':{'value':f'http://www.wikidata.org/entity/Q{900000+i}'},'gameLabel':{'value':f'Dated game {i}'},'earliestDate':{'value':'1995-01-01T00:00:00Z'}} for i in (range(26,29) if 'HAVING' in q else range(1,27))]
   route.fulfill(content_type='application/json',body=json.dumps({'results':{'bindings':rows}}),headers={'access-control-allow-origin':'*'})
  page.route('https://query.wikidata.org/sparql?*',sparql)
  page.route('https://www.wikidata.org/**',lambda r:r.fulfill(content_type='application/json',body='{"entities":{}}'))
  page.goto(f'http://127.0.0.1:{server.server_port}/#advanced/platform=Q188642&platformLabel=Game+Boy+Advance&sort=oldest')
  expect(page.locator('#advancedSort')).to_have_value('oldest');assert not queries
  page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
  assert 'MIN(?publication)' in queries[0] and 'ORDER BY ASC(?earliestDate) STR(?game)' in queries[0]
  assert '?game wdt:P577 ?publication.' in queries[0] and 'FILTER(?publication >=' in queries[0]
  page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records')
  assert 'HAVING(MIN(?publication) > "1995-01-01T00:00:00Z"' in queries[-1] and 'Q900025' in queries[-1]
  assert 'Undated records are omitted' in page.locator('#advancedStatus').inner_text()
  page.locator('#advancedSort').select_option('newest');page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
  assert 'ORDER BY DESC(?earliestDate) STR(?game)' in queries[-1] and 'HAVING' not in queries[-1]
  page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records');assert 'HAVING(MIN(?publication) <' in queries[-1]
  page.locator('#savedSearchName').fill('Chronological');page.locator('#savedSearchSave').click();expect(page.locator('#savedSearchCount')).to_have_text('1 / 24')
  saved=page.evaluate("JSON.parse(localStorage.getItem('agm:saved-searches'))");assert saved[0]['filters']['sort']=='newest'
  page.locator('#advancedReset').click();expect(page.locator('#advancedSort')).to_have_value('id');before=len(queries)
  page.locator('[data-search-restore]').click();expect(page.locator('#advancedSort')).to_have_value('newest');assert len(queries)==before
  page.locator('#advancedShare').click();assert 'sort=newest' in page.locator('#advancedShareUrl').input_value()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert page.evaluate("ProbyAdvanced.decode('sort=invalid').sort")=='id'
  assert page.evaluate("(()=>{try{ProbyAdvanced.query({platform:{id:'Q188642',label:'GBA'},sort:'oldest'},'bad|Q1');return false}catch{return true}})()")
  if width in (390,1440):page.screenshot(path=str(Path(tempfile.gettempdir())/f'ProbyGames-v111-{width}.png'),full_page=True)
  assert not errors,errors;c.close()
 b.close()
server.shutdown()
print('PASS: query-wide oldest/newest date order, date/ID tie pagination, dated-only scope, sort links/bookmarks, reset, malformed cursor, no automatic query, responsive widths')
