"""Mode/engine/series intersections, safe transport, bookmark compatibility and refine links."""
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
entities={'mode':('Q208850','single-player video game','P404'),'engine':('Q643572','Source','P408'),'series':('Q756980','Half-Life','P179')}
base=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch()
 try:
  for width in (320,390,768,1440):
   c=b.new_context(viewport={'width':width,'height':1000});page=c.new_page();queries=[];errors=[]
   page.on('pageerror',lambda e:errors.append(str(e)))
   def api(route):
    args=parse_qs(urlparse(route.request.url).query)
    if args.get('action')==['wbsearchentities']:
     key=args['search'][0];ident,label,_=entities[key];data={'search':[{'id':ident,'label':label,'description':'Fixture entity'},{'id':'Q1','label':'<img src=x onerror=alert(1)>','description':'Literal label'},{'id':'Q0','label':'Invalid'}]}
    else:
     data={'entities':{i:{'id':i,'labels':{'en':{'value':label}},'descriptions':{'en':{'value':'Fixture entity'}}} for i,label,_ in entities.values()}}
    route.fulfill(content_type='application/json',body=json.dumps(data),headers={'access-control-allow-origin':'*'})
   def sparql(route):
    q=parse_qs(urlparse(route.request.url).query)['query'][0];queries.append(q)
    start=26 if 'FILTER(STR(?game) >' in q or 'HAVING' in q else 1
    rows=[{'game':{'value':f'http://www.wikidata.org/entity/Q{900000+i}'},'gameLabel':{'value':f'Intersection game {i}'},'earliestDate':{'value':'2004-01-01T00:00:00Z'}} for i in range(start,29 if start==26 else 27)]
    route.fulfill(content_type='application/json',body=json.dumps({'results':{'bindings':rows}}),headers={'access-control-allow-origin':'*'})
   page.route('https://www.wikidata.org/**',api);page.route('https://query.wikidata.org/sparql?*',sparql)
   page.goto(base+'#advanced/platform=Q1406&platformLabel=Windows');expect(page.locator('#advancedForm')).to_be_visible();assert not queries
   page.evaluate("localStorage.setItem('agm:shelf','{\"keep\":{\"title\":\"Untouched\"}}');localStorage.setItem('agm:collections','[{\"name\":\"Keep\"}]');localStorage.setItem('agm:saved-searches',JSON.stringify([{name:'Legacy',filters:{platform:{id:'Q188642',label:'GBA'},from:'',to:''}}]))")
   page.reload();expect(page.locator('.savedSearchCard')).to_have_count(1)
   for key,(ident,label,prop) in entities.items():
    page.locator('#advancedFind-'+key).fill(key);page.locator('[data-advanced-find="'+key+'"]').click();expect(page.locator('[data-advanced-pick="'+key+'"]')).to_have_count(2);assert not page.locator('#advancedOptions-'+key+' img').count();page.locator('[data-advanced-pick="'+key+'"]').first.click();expect(page.locator('#advancedSelected-'+key)).to_contain_text(ident)
   page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
   for _,(ident,_,prop) in entities.items():assert f'?game wdt:{prop} wd:{ident}.' in queries[-1]
   assert '?game wdt:P400 wd:Q1406.' in queries[-1]
   page.locator('#advancedMore').click();expect(page.locator('#advancedCount')).to_have_text('28 loaded records')
   page.locator('#advancedSort').select_option('oldest');page.locator('#advancedRun').click();expect(page.locator('#advancedCount')).to_have_text('25 loaded records')
   for _,(ident,_,prop) in entities.items():assert f'?game wdt:{prop} wd:{ident}.' in queries[-1]
   page.locator('#savedSearchName').fill('Intersections');page.locator('#savedSearchSave').click();expect(page.locator('.savedSearchCard')).to_have_count(2)
   page.locator('#advancedShare').click();shared=page.locator('#advancedShareUrl').input_value()
   for key,(ident,_,_) in entities.items():assert f'{key}={ident}' in shared
   page.locator('[data-advanced-clear="mode"]').click();page.locator('#savedSearchName').fill('Without mode');page.locator('#savedSearchSave').click();expect(page.locator('.savedSearchCard')).to_have_count(3)
   with page.expect_download() as info:page.locator('#savedSearchExport').click()
   data=Path(info.value.path()).read_bytes();export=json.loads(data);assert export['searches'][1]['filters']['mode']['id']=='Q208850' and export['searches'][2]['filters']['mode'] is None
   before=len(queries);page.locator('#advancedReset').click();page.locator('[data-search-restore]').nth(1).click();expect(page.locator('#advancedSelected-mode')).to_contain_text('Q208850');assert len(queries)==before
   page.goto(shared);expect(page.locator('#advancedSelected-engine')).to_contain_text('Source');assert len(queries)==before
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
   safe=page.evaluate('''()=>{let bad=0;for(const k of ['mode','engine','series']){try{ProbyAdvanced.query({[k]:{id:'Q1} UNION',label:'bad'}})}catch{bad++}}return bad}''');assert safe==3
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:shelf')).keep.title")=='Untouched'
   assert page.evaluate("JSON.parse(localStorage.getItem('agm:collections'))[0].name")=='Keep'
   if width in (390,1440):page.screenshot(path=str(Path(tempfile.gettempdir())/f'ProbyGames-v112-facets-{width}.png'),full_page=True)
   # Each browse page restores its source entity without an implicit advanced query.
   for route,key in [('modes','mode'),('engines','engine'),('series','series')]:
    ident,label,prop=entities[key];page.goto(base+'#'+route+'/'+ident);refine=page.locator('[data-refine-discovery]');expect(refine).to_be_visible();before=len(queries);refine.click();expect(page.locator('#advancedSelected-'+key)).to_contain_text(ident);assert len(queries)==before
   # New searches survive transport into a browser with no bookmarks; legacy imports still work.
   page.evaluate("localStorage.removeItem('agm:saved-searches')");page.reload();page.locator('#savedSearchImport').set_input_files({'name':'searches.json','mimeType':'application/json','buffer':data});expect(page.locator('.savedSearchCard')).to_have_count(3)
   for key,(ident,_,prop) in entities.items():
    q=page.evaluate('(x)=>ProbyAdvanced.query(ProbyAdvanced.decode(x))',f'{key}={ident}');assert f'?game wdt:{prop} wd:{ident}.' in q
   assert not errors,errors;c.close()
  print('PASS: mode/engine/series selection and intersections, both query paths, pagination, injection protection, escaped lookup, bookmark differentiation, legacy/defaults, import/export/restore, filter-only links, browse refinement with no auto-query, preserved local data, 320/390/768/1440px')
 finally:b.close();server.shutdown()
