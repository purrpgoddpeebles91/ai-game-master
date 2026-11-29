'use strict';
const magazine = (() => {
 const data=window.AGM_MAGAZINE_DATA || {entries:[]};
 const seed=data.entries.map(([id,title,platform,provider,url,date,developer])=>({id,title,platform,provider,url,published:date,category:provider==='Libretro'?'Classic release':platform==='Emulators'?'Emulator release':'Source listing',description:developer&&provider==='Libretro'?`Developer: ${developer}`:'',source:'magazine',tags:[platform,provider],feeds:[]}));
 const byId=new Map(seed.map(e=>[e.id,e]));
 const titles=new Intl.Collator(undefined,{numeric:true,sensitivity:'base'});
 const readingStates={want:'Want to read',playing:'Reading',finished:'Read',paused:'On hold'};
 const isPublication=e=>e.provider==='Wikidata · CC0'&&/^Gaming (?:magazine|comics)/i.test(e.platform||'');
 const classicLabels=new Set(seed.filter(e=>e.provider==='Libretro').map(e=>e.platform));
 const platforms=()=>[...new Set([...seed,...remote].map(e=>e.platform))].sort(titles.compare);
 const view={mode:'spotlight',platform:'',query:'',limit:18};
 let remote=[], refresh='', generation=0, checked=false;
 const bundledCatalog=location.protocol==='file:'&&window.AGM_NATIVE===true&&Boolean(window.AGM_READ_BUNDLED_CATALOG);
 const networkCatalog=location.protocol==='https:'||location.protocol==='http:';
 const collate=(list)=>[...new Map(list.map(r=>[r.id,r])).values()];
 const supported=(list)=>list.filter(e=>e?.id&&https(e.url));
 const editorial=(e)=>e.provider||src(e.source).name;
 const shades=['#d0ef73','#ffbd92','#8ee1dc','#eea9cf','#aab9ff'];
 function tile(e,i){
  const tracked=Object.hasOwn(shelf,e.id), states=isPublication(e)?readingStates:playStates, status=shelf[e.id]?.playStatus||'want';
  const label=e.platform||e.category||'Discovery';
  const art=(i%5)+1;
  return `<article class="issue" tabindex="-1" style="--ink:${shades[i%5]}"><div class="issue-badge"><span>${H(label)}</span><span>NO. ${String(i+1).padStart(3,'0')}</span></div><div class="issue-art art-${art}" aria-hidden="true"><b>${H(e.title.slice(0,1))}</b><span>✦</span></div><div class="issue-story"><p class="issue-kicker">${H(editorial(e))}${e.published?' / '+H(e.published):''}</p><h2>${H(e.title)}</h2>${e.description?`<p>${H(e.description.slice(0,170))}</p>`:''}<div class="issue-actions"><label><span class="sr">${isPublication(e)?'Save publication':'Track listing'} ${H(e.title)}</span><select data-issue-track="${H(e.id)}"><option value=""${tracked?'':' selected'}>${tracked?'Remove from shelf…':isPublication(e)?'Add to reading shelf…':'Track game…'}</option>${Object.entries(states).map(([k,v])=>`<option value="${k}"${tracked&&status===k?' selected':''}>${H(v)}</option>`).join('')}</select></label>${isPublication(e)?`<button type="button" class="ghost small" data-detail="${H(e.id)}">Details</button>`:''}${link(e.url,e.provider==='Libretro'?'Source record':'Open listing','button ghost small')}</div></div></article>`;
 }
 function groups(){return supported([...(loaded?all():[]),...Object.values(shelf)]);}
 function entries(){
  const other=groups();
  const newest=[...new Map([...seed.filter(e=>e.provider!=='Libretro'),...remote].map(e=>[e.url.replace(/\/$/,''),e])).values()].sort((a,b)=>(b.published||'').localeCompare(a.published||''));
  let list=view.mode==='latest'?newest:view.mode==='publications'?newest.filter(isPublication):view.mode==='classics'?seed.filter(e=>e.provider==='Libretro'):view.mode==='tracked'?Object.values(shelf):view.mode==='spotlight'&&!view.query&&!view.platform?collate([...other,...newest,...seed.filter(e=>e.provider==='Libretro')]):collate([...seed.filter(e=>e.provider==='Libretro'),...newest,...other]).sort((a,b)=>titles.compare(a.title,b.title));
  const terms=view.query.toLowerCase().split(/\s+/).filter(Boolean);
  return list.filter(e=>(!view.platform||e.platform===view.platform)&&terms.every(q=>[e.title,e.platform,e.category,e.provider,...(e.tags||[])].join(' ').toLowerCase().includes(q)));
 }
 function cards({keep=false}={}){
  const area=$('#issueDeck'); if(!area)return;
  const list=entries();
  const showing=list.slice(0,view.limit);
  if(keep)area.insertAdjacentHTML('beforeend',showing.slice(area.childElementCount).map((e,i)=>tile(e,i+area.childElementCount)).join(''));
  else{area.innerHTML=showing.map(tile).join('')||'<p class="issue-empty">No matches. Try a shorter title or a different platform.</p>';area.scrollTop=0;}
  $('#issueCount').textContent=`${list.length.toLocaleString()} matches · showing ${showing.length}`;
  $('#issueMore').hidden=list.length<=showing.length;
  $('#issueNext').disabled=showing.length<2;
 }
 async function update(){
  const mark=++generation; refresh='Reading the published catalog…';
  const status=()=>{const el=$('#issueRefreshStatus');if(el)el.textContent=refresh};status();
  try{
   const read=async path=>{if(bundledCatalog)return window.AGM_READ_BUNDLED_CATALOG(`catalog/${path}.json`);const response=await fetch(`catalog/${path}.json`,{signal:AbortSignal.timeout(12000),credentials:'omit',cache:'no-cache'});if(!response.ok)throw Error();return response.json()};
   const manifest=await read('index');
   if(!Array.isArray(manifest.shards)||!manifest.shards.every(k=>/^[a-f0-9]$/.test(k)))throw Error();
   const rows=(await Promise.all(manifest.shards.map(read))).flat();
   const incoming=rows.flatMap(r=>{
    if(!Array.isArray(r)||!r.slice(0,7).every(v=>typeof v==='string'))return [];
    const [id,title,platform,provider,href,published,detail]=r,url=https(href);
    if(!url||!title||!id)return [];
    return [{id,title,url,platform,provider,published,category:provider==='Wikidata · CC0'&&/^Gaming (?:magazine|comics)/i.test(platform)?platform:platform==='Emulators'?'Emulator release':'Source listing',description:detail||'',source:'magazine',tags:[platform,provider],feeds:[]}];
   });
   if(mark!==generation)return;
   if(new Set(incoming.map(e=>e.id)).size!==manifest.count)throw Error();
   remote=incoming;for(const x of incoming)byId.set(x.id,x);
   refresh=`${incoming.length.toLocaleString()} accumulated source records in the ${bundledCatalog?'bundled snapshot':'published refresh index'}.`;
   if(route()[0]==='magazine'){
    const field=$('#issuePlatform');if(field){field.innerHTML='<option value="">All indexed platforms</option>'+platforms().map(p=>`<option${p===view.platform?' selected':''}>${H(p)}</option>`).join('');}
    if(view.mode!=='tracked'&&view.mode!=='classics')cards();
   }
  }catch{if(mark===generation)refresh='Couldn’t read the published refresh index; bundled listings are still available.';}
  if(mark===generation)status();
 }
 function show(){
  app.innerHTML=`<section class="issue-intro"><div><p class="issue-kicker">PROBYGAMES / THE PLAY INDEX</p><h1>Find<br><em>your next game.</em></h1></div><div><p>Flip through releases like a magazine. Build a play shelf as you go.</p><div class="row"><a class="button ghost small" href="#arcade">Enter the arcade</a><a class="button ghost small" href="#sources/federated">Search public sources</a></div></div></section><div class="issue-toolbar"><nav aria-label="Discovery sections">${[['spotlight','For you'],['latest','New listings'],['publications','Print & comics'],['classics','Classics'],['tracked','My shelf']].map(([k,t])=>`<button type="button" class="ghost small" data-issue-mode="${k}" aria-pressed="${view.mode===k}">${t}</button>`).join('')}</nav><div class="issue-filters"><input id="issueQuery" type="search" maxlength="120" aria-label="Find a title" placeholder="Find a title" value="${H(view.query)}"><select id="issuePlatform" aria-label="Platform"><option value="">All indexed platforms</option>${platforms().map(p=>`<option${p===view.platform?' selected':''}>${H(p)}</option>`).join('')}</select></div><p id="issueCount" class="quiet" aria-live="polite"></p>${view.mode==='publications'?'<p class="notice issueScope">Gaming magazines, comics and manga: titles and short descriptions are Wikidata metadata (CC0), linked to each source record. This index does not host scans or reproduce articles.</p>':''}${view.mode==='latest'?`<div class="row">${networkCatalog?'<button id="issueRefresh" type="button" class="ghost small">Reload published index</button>':''}<a class="button ghost small" href="https://store.steampowered.com/search/?sort_by=Released_DESC" target="_blank" rel="noopener noreferrer">Browse Steam releases ↗</a></div><p class="quiet" id="issueRefreshStatus" aria-live="polite">${H(refresh||('Bundled release-feed snapshot: '+(data.snapshot||'unavailable')+'. These are provider listings, not a complete release calendar.'))}</p>`:''}</div><div class="issue-deck" id="issueDeck" role="region" tabindex="0" aria-label="Swipe or scroll through game cards"></div><div class="issue-controls row"><button id="issuePrev" class="ghost small">↑ Previous</button><button id="issueNext" class="ghost small">↓ Next</button><button id="issueMore" class="ghost small">Load more</button><a class="button ghost small" href="#backlog">Backlog & collections</a></div><p class="issue-credit">${seed.filter(e=>e.provider==='Libretro').length.toLocaleString()} classic title records · ${classicLabels.size} classic platform labels · <a href="https://github.com/libretro/libretro-database" target="_blank" rel="noopener noreferrer">Libretro Database</a>, adapted under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>. Regional variants grouped; some entries may be missing. Metadata only; no game files.</p>`;
  cards();
  if(!checked&&(networkCatalog||bundledCatalog)){checked=true;void update();}
 }
 function step(n){const deck=$('#issueDeck');if(!deck)return;const list=[...deck.querySelectorAll('.issue')];if(!list.length)return;const top=deck.getBoundingClientRect().top;let idx=list.reduce((i,el,j)=>Math.abs(el.getBoundingClientRect().top-top)<Math.abs(list[i].getBoundingClientRect().top-top)?j:i,0);if(n>0&&idx===list.length-1&&!$('#issueMore').hidden){view.limit+=18;cards({keep:true});}const target=deck.querySelectorAll('.issue')[Math.max(0,idx+n)];if(target)deck.scrollTo({top:target.offsetTop,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
 document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b||route()[0]!=='magazine')return;if(b.dataset.issueMode){view.mode=b.dataset.issueMode;view.query='';view.platform='';view.limit=18;show();$(`[data-issue-mode="${view.mode}"]`).focus();}if(b.id==='issueMore'){view.limit+=18;cards({keep:true});}if(b.id==='issueNext')step(1);if(b.id==='issuePrev')step(-1);if(b.id==='issueRefresh')void update();});
 document.addEventListener('input',e=>{if(e.target.id==='issueQuery'){view.query=e.target.value.trim();view.limit=18;cards();}});
 document.addEventListener('change',e=>{const el=e.target;if(el.id==='issuePlatform'){view.platform=el.value;view.limit=18;cards();return;}if(!el.dataset.issueTrack)return;const id=el.dataset.issueTrack;const entry=byId.get(id)||find(id)||shelf[id];if(!entry)return;if(!el.value){if(Object.hasOwn(shelf,id))delete shelf[id];}else if(Object.hasOwn(playStates,el.value)){shelf[id]={...entry,playStatus:el.value};}save('shelf',shelf);access();toast(el.value?`Moved to ${(isPublication(entry)?readingStates:playStates)[el.value]}`:'Removed from your shelf');if(view.mode==='tracked'&&!el.value)cards();});
 return {show,cards,lookup:id=>byId.get(id),registerTile:(entry,i)=>{byId.set(entry.id,entry);return tile(entry,i);}};
})();
