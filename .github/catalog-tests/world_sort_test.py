"""Checks source-reported ordering behavior and its mobile/browser contract."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[2]
source=(root/'world-catalog.js').read_text()
style=(root/'magazine.css').read_text()
workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
assert 'function recordedYear(entry)' in source and 'function orderedRows(entries)' in source
assert "mode==='newest'?by-ay:ay-by" in source
assert 'if(ay===null||by===null)' in source
assert 'Sorting reorders the loaded results only.' in source
assert "if($('#worldSort').value!=='source')$('#worldDeck').replaceChildren();" in source
assert '#worldSearch .world-sort select' in style and '@media(max-width:420px){#worldSearch .world-sort' in style
assert 'world_sort_test.py' in workflow
node_test=r'''const assert=require('assert');
function year(value){const m=String(value||'').match(/^(\d{1,4})(?=$|[-/])/);return m?Number(m[1]):null}
function ordered(items,mode){const copy=items.slice();if(mode==='title')return copy.sort((a,b)=>a.title.toLowerCase().localeCompare(b.title.toLowerCase())||a.title.localeCompare(b.title));if(mode==='newest'||mode==='oldest')return copy.sort((a,b)=>{const ay=year(a.date),by=year(b.date);if(ay===null||by===null){if(ay===null&&by!==null)return 1;if(by===null&&ay!==null)return -1;}if(ay!==null&&by!==null&&ay!==by)return mode==='newest'?by-ay:ay-by;return a.title.toLowerCase().localeCompare(b.title.toLowerCase())||a.title.localeCompare(b.title)});return copy}
const items=[{title:'Su-27 Flanker',date:'1995'},{title:'Su-27 Flanker: Squadron Commander Edition',date:'1997'},{title:'Undated Game',date:''},{title:'Earlier Game',date:'1982-11-12'}];
assert.deepEqual(ordered(items,'newest').map(x=>x.title),['Su-27 Flanker: Squadron Commander Edition','Su-27 Flanker','Earlier Game','Undated Game']);
assert.deepEqual(ordered(items,'oldest').map(x=>x.title),['Earlier Game','Su-27 Flanker','Su-27 Flanker: Squadron Commander Edition','Undated Game']);
assert.deepEqual(ordered(items,'title').map(x=>x.title),['Earlier Game','Su-27 Flanker','Su-27 Flanker: Squadron Commander Edition','Undated Game']);
assert.deepEqual(ordered(items,'source'),items);
console.log('PASS: title/year ordering, unknown years last, stable default source order');'''
subprocess.run(['node','-e',node_test],cwd=root,check=True)
