"""Portable loaded-result exports: scope, applied filters, safe CSV, pagination and private-data isolation."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import parse_qs,urlparse
import threading,json,csv,io,tempfile
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT));threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch()
 try:
  for width in (320,390,768,1440):
   c=b.new_context(viewport={'width':width,'height':1000});page=c.new_page();queries=[];fail=[False];empty=[False];errors=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def sparql(route):
    q=parse_qs(urlparse(route.request.url).query)['query'][0];queries.append(q)
    if fail[0]:fail[0]=False;route.fulfill(status=503,body='unavailable');return
    start=26 if 'FILTER(STR(?game) >' in q else 1
    titles={1:'=HYPERLINK("https://bad.example")',2:'  +SUM(1,1)',3:'@command',4:'-formula',5:'\tformula',6:'日本語, "quoted"\nNew line'}
    rows=[] if empty[0] else [{'game':{'value':f'http://www.wikidata.org/entity/Q{900000+i}'},'gameLabel':{'value':titles.get(i,f'Game {i}')},'gameDescription':{'value':'A "fixture", with\nlines'},**({'earliestDate':{'value':'2004-01-01T00:00:00Z'}} if i!=7 else {})} for i in range(start,29 if start==26 else 27)]
    route.fulfill(content_type='application/json',body=json.dumps({'results':{'bindings':rows}}),headers={'access-control-allow-origin':'*'})
   page.route('https://query.wikidata.org/sparql?*',sparql)
   page.goto(base+'#advanced/engine=Q643572&engineLabel=Source');expect(page.locator('#advancedForm')).to_be_visible();expect(page.locator('#advancedExportJSON')).to_be_disabled();expect(page.locator('#advancedExportCSV')).to_be_disabled()
   page.evaluate("localStorage.setItem('agm:shelf','{\"PRIVATE_LIBRARY_SECRET\":{\"title\":\"Private\"}}');localStorage.setItem('agm:collections','[\"PRIVATE_COLLECTION\"]')")
   page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records');before=len(queries)
   # Unsubmitted form edits must not relabel already-loaded results.
   page.locator('[data-advanced-clear="engine"]').click();page.locator('#advancedFrom').fill('2020')
   def download(selector):
    with page.expect_download() as d:page.locator(selector).click()
    return Path(d.value.path()).read_bytes()
   raw=download('#advancedExportJSON');data=json.loads(raw)
   assert len(queries)==before and data['loadedCount']==len(data['records'])==25
   assert data['filters']['engine']['id']=='Q643572' and data['filters']['from']=='' and 'engine=Q643572' in data['searchUrl']
   assert data['moreAvailable'] and not data['lastPageFailed'] and data['retrievedAt'] and data['exportedAt']
   assert data['records'][6]['earliestListedPublication']=='' and data['records'][0]['title'].startswith('=')
   assert data['records'][0]['sourceUrl']=='https://www.wikidata.org/wiki/Q900001'
   assert 'PRIVATE_' not in raw.decode() and 'not a complete' in data['scope']
   rawcsv=download('#advancedExportCSV');rows=list(csv.DictReader(io.StringIO(rawcsv.decode('utf-8-sig'))));assert len(rows)==25
   for i in range(5):assert rows[i]['title'].startswith("'")
   assert rows[5]['title']=='日本語, "quoted"\nNew line' and rows[6]['earliest_listed_publication']==''
   assert all(row['loaded_count']=='25' and row['more_available']=='true' and row['last_page_failed']=='false' and 'engine=Q643572' in row['search_url'] for row in rows)
   assert len(queries)==before
   fail[0]=True;page.locator('#advancedMore').click();expect(page.locator('#advancedStatus')).to_contain_text('loaded records are kept')
   failed=json.loads(download('#advancedExportJSON'));assert failed['loadedCount']==25 and failed['lastPageFailed'] and failed['moreAvailable']
   page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records');full=json.loads(download('#advancedExportJSON'));assert full['loadedCount']==28 and not full['moreAvailable'] and not full['lastPageFailed'];assert full['filters']==data['filters']
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
   if width in (390,1440):
    page.locator('.advancedExport').scroll_into_view_if_needed();page.screenshot(path=str(Path(tempfile.gettempdir())/f'ProbyGames-v113-export-{width}.png'))
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:shelf')).PRIVATE_LIBRARY_SECRET.title")=='Private'
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:collections'))[0]")=='PRIVATE_COLLECTION'
   page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records');new=json.loads(download('#advancedExportJSON'));assert new['filters']['engine'] is None and new['filters']['from']=='2020'
   empty[0]=True;page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('0 loaded records');expect(page.locator('#advancedExportJSON')).to_be_disabled()
   page.locator('#advancedReset').click();expect(page.locator('#advancedExportCSV')).to_be_disabled();assert not errors,errors;c.close()
  print('PASS: JSON and UTF-8 CSV downloads, source/filter/retrieval/scope context, unsubmitted edits isolated, no extra queries, 25+3 pagination, failed-page flags/retry, literal JSON + spreadsheet formula neutralization, comma/quote/newline/Unicode roundtrip, undated records, new search/empty/reset controls, preserved private data, 320/390/768/1440px')
 finally:b.close();server.shutdown()
