"""Title discovery intersects before pagination and stays portable without touching private data."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import parse_qs,urlparse
from threading import Thread
import json
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT));Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch()
 try:
  for width in (320,390,768,1440):
   c=b.new_context(viewport={'width':width,'height':1000});page=c.new_page();queries=[];errors=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def respond(route):
    q=parse_qs(urlparse(route.request.url).query)['query'][0];queries.append(q)
    start=26 if 'FILTER(STR(?game) >' in q else 1
    rows=[{'game':{'value':f'http://www.wikidata.org/entity/Q{900000+i}'},'gameLabel':{'value':f'Sonic {i}'}} for i in range(start,29 if start==26 else 27)]
    route.fulfill(content_type='application/json',body=json.dumps({'results':{'bindings':rows}}),headers={'access-control-allow-origin':'*'})
   page.route('https://query.wikidata.org/sparql?*',respond)
   page.goto(base+'#advanced/title=Sonic');expect(page.locator('#advancedTitle')).to_have_value('Sonic');assert not queries
   page.evaluate("localStorage.setItem('agm:shelf','{\"legacy\":{\"title\":\"Keep\"}}');localStorage.setItem('agm:collections','[\"Keep\"]')")
   page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
   assert 'FILTER EXISTS' in queries[-1] and 'LCASE("Sonic")' in queries[-1] and '"en","mul"' in queries[-1]
   page.locator('#advancedTitle').fill('Zelda');page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records');assert 'LCASE("Sonic")' in queries[-1] and 'Zelda' not in queries[-1]
   with page.expect_download() as d:page.locator('#advancedExportJSON').click()
   data=json.loads(Path(d.value.path()).read_text());assert data['filters']['title']=='Sonic' and 'title=Sonic' in data['searchUrl'] and data['loadedCount']==28 and 'Title contains: Sonic' in data['filterSummary']
   page.locator('#advancedShare').click();link=page.locator('#advancedShareUrl').input_value();assert 'title=Zelda' in link
   page.locator('#savedSearchName').fill('Zelda title');page.locator('#savedSearchSave').click();expect(page.locator('.savedSearchCard')).to_have_count(1)
   page.locator('#advancedTitle').fill('Sonic');page.locator('#savedSearchName').fill('Sonic title');page.locator('#savedSearchSave').click();expect(page.locator('.savedSearchCard')).to_have_count(2)
   with page.expect_download() as d:page.locator('#savedSearchExport').click()
   archive=Path(d.value.path()).read_bytes();assert json.loads(archive)['searches'][1]['filters']['title']=='Sonic'
   page.locator('#advancedReset').click();expect(page.locator('#advancedTitle')).to_have_value('');before=len(queries)
   page.locator('[data-search-restore]').first.click();expect(page.locator('#advancedTitle')).to_have_value('Zelda');assert len(queries)==before
   page.locator('#savedSearchImport').set_input_files({'name':'searches.json','mimeType':'application/json','buffer':archive});expect(page.locator('#savedSearchStatus')).to_contain_text('0 searches imported; 2 duplicate')
   checks=page.evaluate(r'''()=>{const f=ProbyAdvanced.decode('title=Sonic&platform=Q188642&sort=newest');const q=ProbyAdvanced.query(f);const text='" ) } UNION { ?x ?y ?z } # \\';const hostile=ProbyAdvanced.query({...f,title:text});let rejected=0;for(const title of ['x','a'.repeat(101),'a\nb',{}])try{ProbyAdvanced.query({...f,title})}catch{rejected++}return {q,hostile,literal:JSON.stringify(text),rejected,round:ProbyAdvanced.decode(ProbyAdvanced.encode({...f,title:'日本語 "title"'})).title}}''')
   assert '?game wdt:P400 wd:Q188642.' in checks['q'] and 'ORDER BY DESC' in checks['q'] and 'FILTER EXISTS' in checks['q']
   assert checks['literal'] in checks['hostile'] and checks['rejected']==4 and checks['round']=='日本語 "title"'
   page.goto(base+'#advanced/title=%3Cimg+src%3Dx+onerror%3Dalert(1)%3E');expect(page.locator('#advancedTitle')).to_have_value('<img src=x onerror=alert(1)>');assert page.locator('#advancedForm img').count()==0
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:shelf')).legacy.title")=='Keep' and page.evaluate("JSON.parse(localStorage.getItem('agm:collections'))[0]")=='Keep'
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors,(width,errors)
   c.close()
  print('PASS title-only/intersected/chronological queries, literal escaping, validation, applied-filter pagination/exports, links, saved search roundtrip/dedup, preserved library, responsive 320/390/768/1440')
 finally:b.close();server.shutdown()
