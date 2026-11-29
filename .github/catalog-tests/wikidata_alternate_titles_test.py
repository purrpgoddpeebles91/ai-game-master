"""Wikidata alternate-title variants stay bounded, attributable and responsive."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json, threading
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[2]
app=(root/'app.js').read_text(); style=(root/'style.css').read_text(); html=(root/'index.html').read_text(); pwa=(root/'pwa.js').read_text(); sw=(root/'sw.js').read_text(); workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
checks={
 'only sourced Wikidata game details request alternate-title aliases': "peopleQid?`<section class=\"wikidataRelease wikidataAlternateTitles\"" in app and 'void loadWikidataAlternateTitles(peopleQid,e.id,e.title)' in app,
 'aliases are read from public entity metadata and bounded per language and overall': 'record.aliases||{}' in app and 'perLanguage>=8' in app and 'items.length>=60' in app,
 'untrusted aliases are deduplicated, title-equivalent names and malformed language tags excluded': '(key&&key===current)' in app and 'seen.has(dedupe)' in app and "normalize('NFKC')" in app and '/^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$/i.test(language)' in app,
 'variants are HTML-escaped and show language codes and source caveat': 'H(item.language)' in app and 'H(item.value)' in app and 'Language codes identify the alias language.' in app and 'View source record' in app,
 'empty and failed lookups are explicit and retryable': 'No alternate-title aliases are listed in this Wikidata record.' in app and 'data-wikidata-alias-retry' in app and 'wikidataAliasRetry' in app,
 'stale responses cannot overwrite another detail record': "$('#detailBody')?.dataset.detailEntryId!==entryId" in app,
 'aliases have a narrow-screen-friendly layout': '.wikidataAlternateTitles ul' in style and '.wikidataAliasLanguage' in style and '@media(max-width:420px)' in style,
 'v105 assets and service worker invalidate the prior shell': 'app.js?v=105' in html and 'style.css?v=105' in html and "register('sw.js?v=105'" in pwa and "const CACHE='agm-shell-v105'" in sw,
 'feature runs in deployment CI': 'wikidata_alternate_titles_test.py' in workflow,
 'private collection data and backup schema are unchanged': "schema:'ai-game-master-collections',version:1" in app and 'function restoreCollections(raw)' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL')+': '+label)
assert all(checks.values()), 'Wikidata alternate-title contract failed'

class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/'

with sync_playwright() as p:
 browser=p.chromium.launch();errors=[]
 try:
  for width in (320,390,768):
   context=browser.new_context(viewport={'width':width,'height':900},is_mobile=width<600,has_touch=width<600)
   context.add_init_script("localStorage.setItem('agm:shelf',JSON.stringify({'local-legacy':{id:'local-legacy',title:'Saved safely',source:'local',category:'Game',url:'https://example.org/game'}}));localStorage.setItem('agm:collections',JSON.stringify([{id:'old-shelf',name:'Old Shelf',items:['local-legacy']}]));")
   page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
   def route_wikidata(route):
    if 'Special:EntityData/' not in urlparse(route.request.url).path:
     route.abort();return
    payload={'entities':{'Q274897':{'aliases':{'fr':[{'language':'fr','value':'Portail'}, {'language':'fr','value':'Portail'}], 'ja':[{'language':'ja','value':'ポータル'}], 'bad tag':[{'value':'Ignored'}], 'en':[{'value':'Portal'}, {'value':'Portal: Still Alive'}, {'value':'A <script>alert(1)</script>'}]}}}}
    route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(payload))
   page.route('https://www.wikidata.org/**',route_wikidata)
   page.route('https://query.wikidata.org/**',lambda r:r.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/sparql-results+json'},body=json.dumps({'head':{'vars':[]},'results':{'bindings':[]}})))
   page.goto(url+'#catalog',wait_until='domcontentloaded');page.wait_for_function("document.querySelector('#app')?.children.length>0")
   page.evaluate("detail({id:'wikidata:Q274897',title:'Portal',source:'magazine',provider:'Wikidata',category:'Game metadata',url:'https://www.wikidata.org/wiki/Q274897',tags:['Wikidata']})")
   panel=page.locator('#wikidataAlternateTitlesPanel');expect(panel).to_be_visible();expect(panel).to_contain_text('Portail');expect(panel).to_contain_text('ポータル');expect(panel).to_contain_text('Portal: Still Alive');assert 'A <script>alert(1)</script>' in panel.locator('#wikidataAlternateTitlesContent').text_content();expect(panel).not_to_contain_text('Ignored')
   expect(panel.locator('li')).to_have_count(4)
   expect(panel.get_by_role('link',name='View source record')).to_have_attribute('href','https://www.wikidata.org/wiki/Q274897')
   assert page.locator('#wikidataAlternateTitlesContent script').count()==0,'alias must be rendered as text, not markup'
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'page overflow at {width}px'
   assert page.locator('#detail').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1'),f'detail overflow at {width}px'
   stored=page.evaluate("({shelf:JSON.parse(localStorage.getItem('agm:shelf')),collections:JSON.parse(localStorage.getItem('agm:collections'))})")
   assert 'local-legacy' in stored['shelf'] and stored['collections'][0]['id']=='old-shelf',stored
   page.evaluate("detail({id:'local-game',title:'Local record',source:'local',provider:'Wikidata',category:'Game metadata',url:'https://example.org/local',tags:[]})")
   expect(page.locator('#wikidataAlternateTitlesPanel')).to_have_count(0)
   assert not errors,errors
   context.close()
 finally:
  browser.close();server.shutdown()
print('PASS: escaped, deduplicated language-tagged aliases, source attribution, local-data preservation and responsive details at 320/390/768px')
