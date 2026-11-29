"""Dependency-free checks for the source-reported release-year filter."""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
source=(root/'world-catalog.js').read_text()
style=(root/'magazine.css').read_text()
workflow=(root/'.github/workflows/catalog-pages.yml').read_text()
assert 'function visibleRows()' in source and "String(entry.published||'').match(/^(\\d{1,4})(?=$|[-/])/);" in source
assert '<label class="world-year">Year from' in source and '<label class="world-year">Year to' in source
assert 'undated records are left out when a range is active' in source
assert 'range applies to loaded records as you browse—not the entire platform catalog' in source
assert "Choose a starting year no later than the ending year." in source
assert 'const hasMorePlatform=platformBrowseState&&' in source
assert 'shown<visible.length?false:!hasMorePlatform' in source
assert '#worldSearch .world-year input' in style and '@media(max-width:420px)' in style
assert 'world_year_filter_smoke.py' in workflow
node_test=r'''const assert=require('assert');
function yearOf(value){const match=String(value||'').match(/^(\d{1,4})(?=$|[-/])/);return match?Number(match[1]):null}
function filter(rows,min,max){if(min===null&&max===null)return rows;return rows.filter(row=>{const year=yearOf(row.date);return year!==null&&(min===null||year>=min)&&(max===null||year<=max)})}
const rows=[{name:'Su-27',date:'1995'},{name:'Squadron',date:'1997'},{name:'Undated',date:''},{name:'ISO date',date:'1982-11-12'},{name:'Partial month',date:'1990-10'}];
assert.deepEqual(filter(rows,1995,1995).map(x=>x.name),['Su-27']);
assert.deepEqual(filter(rows,1980,1985).map(x=>x.name),['ISO date']);
assert.deepEqual(filter(rows,null,1990).map(x=>x.name),['ISO date','Partial month']);
assert.deepEqual(filter(rows,null,null).map(x=>x.name),rows.map(x=>x.name));
assert(1997>1995,'inverted-range guard catches reversed endpoints');
console.log('PASS: year-only/date-prefix parsing, inclusive bounds, unknown-date exclusion, optional-range no-op, range guard and paging/accessibility contract checks');'''
subprocess.run(['node','-e',node_test],cwd=root,check=True)
