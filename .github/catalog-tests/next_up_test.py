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
assert 'function saveNextUpShelf(form)' in source and 'data-next-up-more' in source
assert 'function personalFields(raw)' in source and 'data-personal-entry' in source
assert 'personalRating' in source and 'personalNote' in source and 'personalTags' in source and 'personalByUrl' in source
assert 'function normalizePersonalTags(raw)' in source
assert 'normalizePersonalTags(e.personalTags)' in function
assert 'ratingFactor' in function
assert 'nothing is removed' in source
helper_start = source.index('function addNextUpToCollection(')
helper_end = source.index('\nfunction saveNextUpShelf(', helper_start)
collection_helper = source[helper_start:helper_end]

node_test = r'''const vm=require('vm'),assert=require('assert');
const fn=process.env.NEXT_UP_FN;
function rank({shelf,sessions=[],entries}){
 const context={shelf,sessions,playStates:{want:'To explore',playing:'In progress',finished:'Completed',paused:'On hold'},
  isPublication:e=>/^Gaming (?:magazine|comics)/i.test(e?.category||''),normalizePersonalTags:e=>Array.isArray(e)?e.filter(Boolean).map(t=>t.toLowerCase()):[],https:u=>typeof u==='string'&&u.startsWith('https:')?u:'',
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
const love={id:'fav-anchor',title:'Favorite anchor',url:'https://games.test/fav-anchor',category:'Favorite category',tags:['rare-favorite-tag'],playStatus:'playing',personalRating:5};
const dislike={id:'dislike-anchor',title:'Disliked anchor',url:'https://games.test/dislike-anchor',category:'Disliked category',tags:['rare-disliked-tag'],playStatus:'playing',personalRating:1};
const favoritePick={id:'favorite-pick',title:'Z Favorite Match',url:'https://games.test/favorite-pick',category:'Candidate',tags:['rare-favorite-tag']};
const dislikedPick={id:'disliked-pick',title:'A Disliked Match',url:'https://games.test/disliked-pick',category:'Candidate',tags:['rare-disliked-tag']};
const rated=rank({shelf:{[love.id]:love,[dislike.id]:dislike},entries:[favoritePick,dislikedPick]});
assert.equal(rated[0].item.id,'favorite-pick','explicit high ratings strengthen matching tag signals over low-rated items');
const explicit={id:'explicit-anchor',title:'Explicit',url:'https://games.test/explicit',category:'Game',tags:['source-tag'],personalTags:['cozy','puzzle']};
const explicitPick={id:'explicit-pick',title:'Puzzle pick',url:'https://games.test/explicit-pick',category:'Utility',tags:['puzzle']};
const explicitRows=rank({shelf:{[explicit.id]:explicit},entries:[explicitPick]});
assert.equal(explicitRows.length,1,'a user-authored preference tag matches a loaded listing');
assert(explicitRows[0].shared.some(t=>t.tag==='puzzle'));
assert(!explicitRows[0].shared.some(t=>t.tag==='source-tag'),'source tags remain distinct from user-authored personal tags');
const neutral=rank({shelf:{[love.id]:{...love,personalRating:null},[dislike.id]:{...dislike,personalRating:null}},entries:[favoritePick,dislikedPick]});
assert.equal(neutral[0].item.id,'disliked-pick','unrated entries keep neutral legacy weighting and deterministic title order');
const collectionFn=process.env.NEXT_UP_COLLECTION_FN;
const item1={id:'game-a',title:'Game A',url:'https://games.test/a',tags:['fantasy console'],license:'CC0'};
const item2={id:'game-b',title:'Game B',url:'https://games.test/b',tags:['pico-8'],provider:'PICO-8 on itch.io'};
const shelf={},collections=[],collectionRows=[{item:item1},{item:item2}];
const add=vm.runInNewContext(collectionFn+'; addNextUpToCollection', {shelf,collections,Date,Math});
let result=add(collectionRows,'Shortlist');
assert.equal(result.created,true);assert.equal(result.backlogAdded,2);assert.equal(result.shelfAdded,2);
assert.deepEqual(Object.keys(shelf).sort(),['game-a','game-b']);
assert.equal(shelf['game-a'].license,'CC0','source/license metadata remains intact');
const originalId=result.collection.id;
result=add([{item:item1}],'shortlist');
assert.equal(result.collection.id,originalId,'existing shelf is reused case-insensitively');
assert.equal(result.created,false);assert.equal(result.backlogAdded,0);assert.equal(result.shelfAdded,0,'existing entries are not duplicated');
assert.equal(collections.length,1);assert.equal(result.collection.items.length,2);
const full=Array.from({length:100},(_,i)=>({id:String(i),name:'Shelf '+i,items:[]}));
assert.equal(vm.runInNewContext(collectionFn+'; addNextUpToCollection', {shelf:{},collections:full,Date,Math})(collectionRows,'Overflow'),null,'collection limit is respected');
console.log('Next up ranking, exclusions, progress weighting, local shelf creation, merge safety and limits passed');'''
import os
os.environ['NEXT_UP_FN'] = function
os.environ['NEXT_UP_COLLECTION_FN'] = collection_helper
subprocess.run(['node', '-e', node_test], cwd=root, env=os.environ, check=True)
