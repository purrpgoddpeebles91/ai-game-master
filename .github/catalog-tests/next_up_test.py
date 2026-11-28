"""Behavior tests for the local metadata-matched Next up shortlist."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
source = (root / 'app.js').read_text()
start = source.index('function nextUpRows(){')
end = source.index('\nlet nextUpQuery=', start)
function = source[start:end]
assert "case 'next-up':nextUp()" in source
assert "id==='nextUpQuery'" in source and "data-next-up-more" in source
assert 'nextUpCache=null' in source and "'shelf','sessions','local'" in source

node_test = r'''const vm=require('vm'),assert=require('assert');
const fn=process.env.NEXT_UP_FN;
function rank({shelf,sessions=[],entries}){
 const context={shelf,sessions,playStates:{want:'To explore',playing:'In progress',finished:'Completed',paused:'On hold'},
  isPublication:e=>/^Gaming (?:magazine|comics)/i.test(e?.category||''),https:u=>typeof u==='string'&&u.startsWith('https:')?u:'',
  all:()=>entries,nextUpCache:null};
 return vm.runInNewContext(fn+'\nnextUpRows()',context);
}
const saved={id:'saved-1',title:'Space Quest',url:'https://games.test/saved',category:'Game',tags:['space','adventure'],playStatus:'playing'};
const best={id:'match',title:'Space Adventure',url:'https://games.test/match',category:'Game',tags:['space','adventure']};
const categoryOnly={id:'category',title:'Other Game',url:'https://games.test/category',category:'Game',tags:['sports']};
const noMatch={id:'unrelated',title:'Other',url:'https://games.test/other',category:'Utility',tags:['finance']};
const print={id:'print',title:'Magazine',url:'https://games.test/print',category:'Gaming magazine',tags:['space']};
const licenseNoise={id:'license',title:'License-only',url:'https://games.test/license',category:'Utility',tags:['MIT'],license:'MIT'};
const statusNoise={id:'status',title:'Status-only',url:'https://games.test/status',category:'Utility',tags:['Archived project']};
let rows=rank({shelf:{[saved.id]:saved},entries:[saved,best,categoryOnly,noMatch,print,licenseNoise,statusNoise]});
assert.deepEqual(rows.map(x=>x.item.id),['match','category']);
assert.deepEqual(rows[0].shared.map(x=>x.tag).sort(),['adventure','space']);assert(rows[0].categoryMatch);
const savedAdventure={id:'saved-2',title:'Adventure saved',url:'https://games.test/saved-adventure',category:'Game',tags:['adventure'],playStatus:'finished'};
const current={id:'current',title:'Current',url:'https://games.test/current',category:'Utility',tags:['space']};
const adventure={id:'adventure',title:'Adventure',url:'https://games.test/adventure',category:'Utility',tags:['adventure']};
const playingRank=rank({shelf:{[saved.id]:saved,[savedAdventure.id]:savedAdventure},entries:[current,adventure]});
const finishedRank=rank({shelf:{[saved.id]:{...saved,playStatus:'finished'},[savedAdventure.id]:{...savedAdventure,playStatus:'playing'}},entries:[current,adventure]});
assert.equal(playingRank[0].item.id,'current');assert.equal(finishedRank[0].item.id,'adventure','tracked status changes ranking signal');
assert.equal(rank({shelf:{},entries:[best]}).length,0,'cold start does not invent preferences');
assert.equal(rank({shelf:{[saved.id]:saved},entries:[best]}).length,1);
console.log('Next up ranking, explanations, exclusions, saved-item filtering, status weighting and cold-start behavior passed');'''
import os
os.environ['NEXT_UP_FN'] = function
subprocess.run(['node', '-e', node_test], cwd=root, env=os.environ, check=True)
