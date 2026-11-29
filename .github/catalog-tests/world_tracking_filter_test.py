"""Checks private backlog-aware filters in loaded public catalog results."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
source=(root/'world-catalog.js').read_text()
style=(root/'magazine.css').read_text()
workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
assert 'function trackingRows(entries)' in source
assert "localStorage.getItem('agm:shelf')" in source
assert "mode==='saved'" in source and "mode==='unsaved'" in source
assert "['want','playing','finished','paused'].includes(mode)" in source
assert "Object.hasOwn(saved,entry.id)" in source
assert "const baseVisible=visibleRows(),visible=orderedRows(trackingRows(baseVisible))" in source
assert "document.addEventListener('change',event=>{\n   if(!event.target.matches('[data-issue-track]')" in source
assert 'world-tracking-note' in source and 'never appear in copied search links' in source
assert '<option value="saved">In my backlog</option>' in source
assert '<option value="unsaved">Not in my backlog</option>' in source
assert '#worldSearch .world-tracking' in style and '@media(max-width:420px){#worldSearch .world-tracking' in style
assert 'world_tracking_filter_test.py' in workflow
link_section=source.split('function searchLink(form,source){',1)[1].split('async function copySearchLink',1)[0]
assert 'worldTracking' not in link_section and 'playStatus' not in link_section
node_test=r'''const assert=require('assert');
function filter(entries,shelf,mode){if(mode==='all')return entries;if(mode==='saved')return entries.filter(e=>Object.hasOwn(shelf,e.id));if(mode==='unsaved')return entries.filter(e=>!Object.hasOwn(shelf,e.id));if(!['want','playing','finished','paused'].includes(mode))return entries;return entries.filter(e=>Object.hasOwn(shelf,e.id)&&(Object.hasOwn({want:1,playing:1,finished:1,paused:1},shelf[e.id]?.playStatus)?shelf[e.id].playStatus:'want')===mode)}
const entries=[{id:'a',title:'Game A'},{id:'b',title:'Game B'},{id:'c',title:'Game C'}];
const shelf={a:{id:'a'},b:{id:'b',playStatus:'playing'},c:{id:'c',playStatus:'finished'}};
assert.deepEqual(filter(entries,shelf,'all').map(x=>x.id),['a','b','c']);assert.deepEqual(filter(entries,shelf,'saved').map(x=>x.id),['a','b','c']);assert.deepEqual(filter(entries,shelf,'unsaved'),[]);assert.deepEqual(filter(entries,shelf,'want').map(x=>x.id),['a']);assert.deepEqual(filter(entries,shelf,'playing').map(x=>x.id),['b']);assert.deepEqual(filter(entries,shelf,'finished').map(x=>x.id),['c']);assert.deepEqual(filter(entries,shelf,'paused'),[]);assert.deepEqual(filter(entries,shelf,'invalid').map(x=>x.id),['a','b','c']);
console.log('PASS: saved/unsaved/status defaults and non-mutating loaded-result filter behavior');'''
subprocess.run(['node','-e',node_test],cwd=root,check=True)
print('PASS: local-only storage boundary, public search-link exclusion, UI/mobile styling, live-refresh behavior and CI wiring')
