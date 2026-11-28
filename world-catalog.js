'use strict';
const worldCatalog = (() => {
 const base='catalog/world-2026-10-30/';
 const normal=s=>s.normalize('NFKD').toLowerCase().replace(/\p{M}/gu,'').trim();
 const key=s=>[...s].slice(0,2).map(c=>c.codePointAt(0).toString(16)).join('-');
 let manifest, rows=[], limit=0, token=0;
 async function read(path){
  if(location.protocol==='file:'&&window.AGM_NATIVE===true&&window.AGM_READ_BUNDLED_CATALOG){
   return window.AGM_READ_BUNDLED_CATALOG(base+path);
  }
  const response=await fetch(base+path,{credentials:'omit',signal:AbortSignal.timeout(18000)});
  if(!response.ok)throw Error('Catalog not available');
  return response.json();
 }
 async function index(){
  if(manifest)return manifest;
  const data=await read('index.json');
  if(!Number.isSafeInteger(data.count)||!Array.isArray(data.keys)||!data.platforms)throw Error('Catalog index not available');
  return manifest=data;
 }
 function draw(){
  const deck=$('#worldDeck');if(!deck)return;
  const offset=deck.childElementCount;
  deck.insertAdjacentHTML('beforeend',rows.slice(offset,limit).map((e,i)=>magazine.registerTile(e,i+offset)).join(''));
  $('#worldCount').textContent=rows.length?`${rows.length.toLocaleString()} matches · showing ${deck.childElementCount.toLocaleString()}`:'No matching titles in this catalog.';
  $('#worldMore').hidden=limit>=rows.length;
 }
 async function search(form){
  const mark=++token, q=normal(form.elements.titlePrefix.value), platform=form.elements.platform?.value||'';
  const current=()=>mark===token&&$('#worldSearch')===form;
  $('#worldDeck').replaceChildren(); $('#worldMore').hidden=true;
  if(!q){$('#worldCount').textContent='Enter the beginning of a game title.';return;}
  $('#worldCount').textContent='Looking up titles…';
  try{
   const meta=await index(), prefix=key(q);
   const shard=meta.keys.includes(prefix)?await read(`titles/${prefix}.json`):[];
   if(!current())return;
   rows=shard.filter(([id,title,,platforms])=>/^Q[1-9][0-9]*$/.test(id)&&typeof title==='string'&&Array.isArray(platforms)&&normal(title).startsWith(q)&&(!platform||platforms.includes(platform))).map(([id,title,date,platforms])=>{
    const labels=platforms.map(p=>meta.platforms[p]).filter(Boolean);
    return {id:`wikidata-${id}`,title,platform:labels[0]||'',provider:'Wikidata',url:`https://www.wikidata.org/wiki/${id}`,published:date,category:'Game metadata',description:labels.length>1?labels.join(' · '):'',source:'magazine',tags:['Wikidata',...labels],feeds:[]};
   });
   limit=18;draw();
   if([...q].length===1)$('#worldCount').textContent+=' Type another character to find longer titles.';
  }catch{if(current())$('#worldCount').textContent='This part of the catalog isn’t available right now. Try again online.';}
 }
 function show(){
  ++token;rows=[];
  app.innerHTML=`<section class="issue-intro"><div><p class="issue-kicker">CARTRIDGE CLUB / WORLD CATALOG</p><h1>Deep<br><em>Index.</em></h1></div><div><p id="worldSummary" aria-live="polite">Search Wikidata game metadata by the beginning of a title.</p><a class="button ghost small" href="#magazine">Back to the discovery feed</a></div></section><div class="issue-toolbar"><form id="worldSearch" class="row"><input name="titlePrefix" type="search" required maxlength="120" aria-label="Beginning of title" placeholder="Try Super Mario"><select name="platform" aria-label="Platform"><option value="">All linked platforms</option></select><button class="button small" type="submit">Find titles</button></form><p id="worldCount" class="quiet" aria-live="polite">Enter the beginning of a game title.</p></div><div class="issue-deck" id="worldDeck" role="region" tabindex="0" aria-label="Swipe or scroll through catalog results"></div><div class="issue-controls row"><button id="worldMore" class="ghost small" type="button" hidden>Load more</button><a class="button ghost small" href="#backlog">Full play tracker</a></div><p class="issue-credit">Source: <a href="https://www.kaggle.com/datasets/kaitoland/wikidata-video-games-catalog" target="_blank" rel="noopener noreferrer">Wikidata game snapshot</a> and <a href="https://query-next.wikidata.org/" target="_blank" rel="noopener noreferrer">incremental Wikidata updates</a>, <a href="https://creativecommons.org/publicdomain/zero/1.0/" target="_blank" rel="noopener noreferrer">CC0</a>. Metadata only. Releases and platforms can be missing. This catalog is separate from New listings and from the Libretro classics; the same game might appear in both.</p>`;
  const form=$('#worldSearch');
  form.addEventListener('submit',event=>{event.preventDefault();void search(form);});
  form.elements.platform.addEventListener('change',()=>{if(form.elements.titlePrefix.value.trim())void search(form);});
  $('#worldMore').addEventListener('click',()=>{limit+=18;draw();});
  void index().then(meta=>{
   if($('#worldSearch')!==form)return;
   const opts=Object.entries(meta.platforms).filter(([,label])=>label).sort((a,b)=>a[1].localeCompare(b[1]));
   for(const [id,label] of opts)form.elements.platform.add(new Option(label,id));
   const updated=typeof meta.latestEditWindowEnd==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(meta.latestEditWindowEnd);
   $('#worldSummary').textContent=`${meta.count.toLocaleString()} searchable game records · ${updated?`Wikidata edit windows processed through ${meta.latestEditWindowEnd.slice(0,16).replace('T',' ')} UTC`:'Wikidata snapshot, October 30, 2026 (JST)'}`;
  }).catch(()=>{if($('#worldSearch')===form)$('#worldSummary').textContent='The index couldn’t load. Try again online.';});
 }
 return {show};
})();
