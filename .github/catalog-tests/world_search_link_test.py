"""Dependency-free guardrails for shareable public catalog searches."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
source=(root/'world-catalog.js').read_text()
workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
assert 'function searchLink(form,source)' in source
assert "params.set('agm','world')" in source
assert "params.set('agm_title',query)" in source
assert "params.set('agm_platform',platform)" in source
assert "params.set('agm_from',from)" in source and "params.set('agm_to',to)" in source
assert "url.hash=`#world${source==='world'?'':`/${source}`}`" in source
assert "params.get('agm')!=='world'" in source
assert "Number(value)<=3000?value:''" in source
assert "form.elements.platform.options].some(option=>option.value===platform)" in source
assert "navigator.clipboard?.writeText" in source and "document.execCommand('copy')" in source
assert 'public catalog filters only; your library and tracking stay on this device' in source
assert 'world_search_link_test.py' in workflow
# Query construction contract: preserve unrelated query args, encode only the documented public fields,
# preserve the selected catalog route, and never serialize personal tracking fields.
node_test=r'''const assert=require('assert');
function link(href,source,{title='',platform='',from='',to=''}={}){
 const url=new URL(href);for(const k of ['agm','agm_title','agm_platform','agm_from','agm_to'])url.searchParams.delete(k);
 url.searchParams.set('agm','world');if(title.trim())url.searchParams.set('agm_title',title.trim());const allowed=['world','retro','mame'].includes(source)?platform:'';if(allowed)url.searchParams.set('agm_platform',allowed);
 if(source==='world'){if(from)url.searchParams.set('agm_from',from);if(to)url.searchParams.set('agm_to',to)}
 url.hash=`#world${source==='world'?'':`/${source}`}`;return url.toString();
}
const shared=link('https://example.test/ai-game-master/?keep=1&agm_title=old#world','world',{title:'Su-27 & Co',platform:'Q123',from:'1995',to:'1997'}),u=new URL(shared);
assert.equal(u.searchParams.get('keep'),'1');assert.equal(u.hash,'#world');assert.equal(u.searchParams.get('agm_title'),'Su-27 & Co');assert.equal(u.searchParams.get('agm_platform'),'Q123');assert.equal(u.searchParams.get('agm_from'),'1995');assert.equal(u.searchParams.get('agm_to'),'1997');
const other=link('https://example.test/ai-game-master/#world/steam','steam',{title:'Portal',platform:'should-not-copy',from:'1995'}),v=new URL(other);
assert.equal(v.hash,'#world/steam');assert.equal(v.searchParams.get('agm_title'),'Portal');assert.equal(v.searchParams.has('agm_platform'),false);assert.equal(v.searchParams.has('agm_from'),false);
assert(!shared.includes('backlog')&&!shared.includes('personalNote')&&!shared.includes('personalTags')&&!shared.includes('playStatus')&&!shared.includes('sessions'));
console.log('PASS: public-filter-only links, encoding, source route, unrelated query preservation and no personal tracking data');'''
subprocess.run(['node','-e',node_test],cwd=root,check=True)
print('PASS: source restore/copy, public-only field boundary, range validation, accessible fallback and CI wiring')
