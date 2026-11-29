'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('app.js','utf8');
const start=source.indexOf('function importShelfArchive(raw){');
const end=source.indexOf('\nfunction restoreCollections',start);
assert(start>=0&&end>start,'shelf import function exists');
const fn=source.slice(start,end);
function setup(){
 const context={collections:[{id:'old',name:'Favorites',items:['keep']}],shelf:{keep:{id:'keep',url:'https://example.org/keep',title:'Keep',personalNote:'private note',personalRating:5}},local:[],calls:[],rendered:false,toastText:'',URL};
 vm.createContext(context);
 vm.runInContext(`
 function https(value){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:''}catch{return ''}}
 function all(){return [{id:'known',url:'https://source.example/game',title:'Known from catalog',source:'ifdb',category:'Interactive fiction'}]}
 function localEntry(raw){const url=https(raw.url);if(!url||!raw.title)return null;return{id:'local:'+url,url,title:raw.title.trim().slice(0,160),source:'local',category:String(raw.category||'Imported').slice(0,80),description:String(raw.description||'').slice(0,260),tags:Array.isArray(raw.tags)?raw.tags.filter(x=>typeof x==='string').slice(0,20):[]}}
 function storeLocal(rows){local.push(...rows);return true}
 function save(key,value){calls.push([key,JSON.parse(JSON.stringify(value))]);return true}
 function render(){rendered=true}
 function toast(text){toastText=text}
 `,context);
 vm.runInContext(fn+';this.importShelfArchive=importShelfArchive;',context);return context;
}
const c=setup();
const result=c.importShelfArchive(JSON.stringify({schema:'ai-game-master-shelf',version:1,collection:{name:'Favorites'},entries:[
 {title:'Known imported',url:'https://source.example/game',source:'ifdb',provider:'IFDB',tags:['interactive fiction'],personalNote:'must not import',personalRating:1},
 {title:'New link',url:'https://another.example/game',source:'github',provider:'GitHub',license:'MIT',description:'Source description',personalTags:['private']},
 {title:'Duplicate',url:'https://another.example/game',personalNote:'ignored'},
 {title:'Bad link',url:'http://insecure.example/'}
]}));
assert.equal(result.name,'Favorites (imported 2)');
assert.equal(result.entries,2);
assert.deepEqual(c.collections[1].items,['known','local:https://another.example/game']);
assert.equal(c.shelf['local:https://another.example/game'].title,'New link');
assert(!Object.hasOwn(c.shelf['local:https://another.example/game'],'personalRating'));
assert(!Object.hasOwn(c.shelf['local:https://another.example/game'],'personalTags'));
assert.equal(c.shelf.keep.personalNote,'private note');
assert(!Object.hasOwn(c.shelf.known,'personalNote'));
assert(!Object.hasOwn(c.local[0],'personalTags'));
assert.equal(c.local[0].provider,'GitHub');
assert.equal(c.local[0].license,'MIT');
assert.equal(c.local[0].description,'Source description');
assert(c.calls.some(x=>x[0]==='shelf')&&c.calls.some(x=>x[0]==='collections'));
assert(c.rendered&&c.toastText.includes('Private tracking details were not imported.'));
for(const value of [
 {schema:'ai-game-master-collections',version:1,collection:{name:'Wrong'},entries:[]},
 {schema:'ai-game-master-shelf',version:2,collection:{name:'Wrong'},entries:[]},
 {schema:'ai-game-master-shelf',version:1,collection:{name:'Empty invalid'},entries:[{title:'No HTTPS',url:'http://bad.example'}]},
])assert.throws(()=>setup().importShelfArchive(JSON.stringify(value)));
assert.throws(()=>setup().importShelfArchive('x'.repeat(5_000_001)));
console.log('collection shelf import checks passed');
