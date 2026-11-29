'use strict';
const worldCatalog = (() => {
 const catalogs={world:'catalog/world-2026-10-30/',fiction:'catalog/ifdb-2026-09-01/',steam:'catalog/opengamedb-steam/',fantasy:'catalog/fcdb/',j2me:'catalog/libretro-j2me/',retro:'catalog/opengamedb-platforms/',mame:'catalog/mame-software/'};
 const labels={world:'Wikidata',fiction:'Interactive fiction',steam:'Steam',fantasy:'Fantasy consoles',j2me:'Java mobile',retro:'Console & PC',mame:'MAME software'};
 let allStatus=null;
 const normal=s=>s.normalize('NFKD').toLowerCase().replace(/\p{M}/gu,'').trim();
 const key=s=>[...s].slice(0,2).map(c=>c.codePointAt(0).toString(16)).join('-');
 const manifests={};
 let rows=[], limit=0, token=0, platformBrowseState=null;
 function yearRange(){
  const form=$('#worldSearch');
  const min=Number(form?.elements.yearFrom?.value), max=Number(form?.elements.yearTo?.value);
  return {active:form?.elements.yearFrom&&(form.elements.yearFrom.value!==''||form.elements.yearTo.value!==''),min:form?.elements.yearFrom?.value===''?null:min,max:form?.elements.yearTo?.value===''?null:max};
 }
 function sharedParams(){return new URLSearchParams(location.search)}
 function restoreSharedSearch(form,source){
  const params=sharedParams();if(params.get('agm')!=='world')return;
  const query=(params.get('agm_title')||'').slice(0,120),platform=params.get('agm_platform')||'';
  form.elements.titlePrefix.value=query;
  const validYear=value=>/^\d{1,4}$/.test(value||'')&&Number(value)>=1&&Number(value)<=3000?value:'';
  if(source==='world'){form.elements.yearFrom.value=validYear(params.get('agm_from'));form.elements.yearTo.value=validYear(params.get('agm_to'));}
  if(form.elements.platform&&!form.elements.platform.disabled&&platform&&[...form.elements.platform.options].some(option=>option.value===platform))form.elements.platform.value=platform;
  if(query||(form.elements.platform?.value&&source!=='all'))void search(form,source);
 }
 function searchLink(form,source){
  const url=new URL(location.href),params=url.searchParams;
  for(const key of ['agm','agm_title','agm_platform','agm_from','agm_to'])params.delete(key);
  params.set('agm','world');
  const query=form.elements.titlePrefix.value.trim();if(query)params.set('agm_title',query);
  const platform=form.elements.platform&&!form.elements.platform.disabled?form.elements.platform.value:'';if(platform)params.set('agm_platform',platform);
  if(source==='world'){
   const from=form.elements.yearFrom?.value||'',to=form.elements.yearTo?.value||'';
   if(from)params.set('agm_from',from);if(to)params.set('agm_to',to);
  }
  url.hash=`#world${source==='world'?'':`/${source}`}`;return url.toString();
 }
 async function copySearchLink(form,source){
  const status=$('#worldShareStatus'),range=yearRange();
  if(range.min!==null&&range.max!==null&&range.min>range.max){status.textContent='Fix the year range before copying this search link.';return;}
  const value=searchLink(form,source);
  try{
   if(navigator.clipboard?.writeText)await navigator.clipboard.writeText(value);
   else throw Error('Clipboard unavailable');
   $('#worldShareFallback').hidden=true;status.textContent='Search link copied. It includes public catalog filters only; your library and tracking stay on this device.';
  }catch{
   const field=document.createElement('textarea');field.value=value;field.readOnly=true;field.setAttribute('aria-label','Search link to copy');field.style.cssText='position:fixed;left:8px;bottom:8px;width:min(92vw,680px);z-index:20';document.body.append(field);field.select();
   const copied=document.execCommand('copy');field.remove();const fallback=$('#worldShareFallback');fallback.hidden=copied;if(!copied){fallback.value=value;fallback.focus();fallback.select();}status.textContent=copied?'Search link copied. It includes public catalog filters only; your library and tracking stay on this device.':'Copy didn’t work here—select the link below to copy it.';
  }
 }
 function visibleRows(){
  const range=yearRange();
  if(!range.active)return rows;
  return rows.filter(entry=>{
   const match=String(entry.published||'').match(/^(\d{1,4})(?=$|[-/])/);
   if(!match)return false;
   const year=Number(match[1]);
   return (range.min===null||year>=range.min)&&(range.max===null||year<=range.max);
  });
 }
 function recordedYear(entry){
  const match=String(entry.published||'').match(/^(\d{1,4})(?=$|[-/])/);
  return match?Number(match[1]):null;
 }
 function trackingRows(entries){
  const mode=$('#worldTracking')?.value||'all';
  if(mode==='all')return entries;
  let saved={};
  try{const raw=localStorage.getItem('agm:shelf'),parsed=raw?JSON.parse(raw):{};if(parsed&&typeof parsed==='object'&&!Array.isArray(parsed))saved=parsed;}catch{}
  if(mode==='saved')return entries.filter(entry=>Object.hasOwn(saved,entry.id));
  if(mode==='unsaved')return entries.filter(entry=>!Object.hasOwn(saved,entry.id));
  if(!['want','playing','finished','paused'].includes(mode))return entries;
  return entries.filter(entry=>Object.hasOwn(saved,entry.id)&&(Object.hasOwn({want:1,playing:1,finished:1,paused:1},saved[entry.id]?.playStatus)?saved[entry.id].playStatus:'want')===mode);
 }
 function orderedRows(entries){
  const mode=$('#worldSort')?.value||'source', copy=entries.slice();
  if(mode==='title')return copy.sort((a,b)=>normal(a.title).localeCompare(normal(b.title))||a.title.localeCompare(b.title));
  if(mode==='newest'||mode==='oldest')return copy.sort((a,b)=>{
   const ay=recordedYear(a),by=recordedYear(b);
   if(ay===null||by===null){if(ay===null&&by!==null)return 1;if(by===null&&ay!==null)return -1;}
   if(ay!==null&&by!==null&&ay!==by)return mode==='newest'?by-ay:ay-by;
   return normal(a.title).localeCompare(normal(b.title))||a.title.localeCompare(b.title);
  });
  return copy;
 }
 async function read(source,path){
  const base=catalogs[source];
  if(location.protocol==='file:'&&window.AGM_NATIVE===true&&window.AGM_READ_BUNDLED_CATALOG){
   return window.AGM_READ_BUNDLED_CATALOG(base+path);
  }
  const response=await fetch(base+path,{credentials:'omit',signal:AbortSignal.timeout(18000)});
  if(!response.ok)throw Error('Catalog not available');
  return response.json();
 }
 async function index(source){
  if(manifests[source])return manifests[source];
  const data=await read(source,'index.json');
  if(!Number.isSafeInteger(data.count)||!Array.isArray(data.keys)||!data.platforms)throw Error('Catalog index not available');
  return manifests[source]=data;
 }
 function draw(){
  const deck=$('#worldDeck');if(!deck)return;
  const baseVisible=visibleRows(),visible=orderedRows(trackingRows(baseVisible)),offset=deck.childElementCount;
  deck.insertAdjacentHTML('beforeend',visible.slice(offset,limit).map((e,i)=>magazine.registerTile(e,i+offset)).join(''));
  const range=yearRange(),shown=deck.childElementCount,trackingMode=$('#worldTracking')?.value||'all';
  const summary=platformBrowseState?(range.active?`${Number.isSafeInteger(platformBrowseState.total)?platformBrowseState.total.toLocaleString()+' ':''}Wikidata platform records · ${baseVisible.length.toLocaleString()} year matches among ${rows.length.toLocaleString()} loaded · showing ${shown.toLocaleString()}`:`${Number.isSafeInteger(platformBrowseState.total)?platformBrowseState.total.toLocaleString()+' ':''}Wikidata platform records · showing ${shown.toLocaleString()}`):range.active?`${baseVisible.length.toLocaleString()} records with source-reported years in range · ${rows.length.toLocaleString()} loaded · showing ${shown.toLocaleString()}`:rows.length?`${rows.length.toLocaleString()} ${allStatus?'source matches':'matches'} · showing ${shown.toLocaleString()}`:(allStatus?'No matches in the sources that loaded.':'No matching titles in this catalog.');
  const sortLabel={title:'title A–Z',newest:'source year, newest first',oldest:'source year, oldest first'}[$('#worldSort')?.value];
  const sortNote=sortLabel?` · sorted by ${sortLabel}${platformBrowseState?' among loaded records':''}`:'';
  const trackingLabel={saved:'in your backlog',unsaved:'not in your backlog',want:'To explore / want to read',playing:'In progress / reading',finished:'Completed / read',paused:'On hold'}[trackingMode];
  const trackingNote=trackingLabel?` · ${visible.length.toLocaleString()} ${trackingLabel} among ${baseVisible.length.toLocaleString()} loaded results`:'';
  $('#worldCount').textContent=range.active&&!baseVisible.length&&rows.length?`No records with a source-reported year in this range among ${rows.length.toLocaleString()} loaded records.`:summary+sortNote+trackingNote+(allStatus?.missing.length?` · unavailable: ${allStatus.missing.join(', ')}`:'');
  const hasMorePlatform=platformBrowseState&&(Number.isSafeInteger(platformBrowseState.total)?rows.length<platformBrowseState.total:platformBrowseState.hasMore);
  $('#worldMore').hidden=platformBrowseState?(shown<visible.length?false:!hasMorePlatform):limit>=visible.length;
 }
 function worldRecord([id,title,date,platforms],meta){
  const platformLabels=platforms.map(p=>meta.platforms[p]).filter(Boolean);
  return {id:`wikidata-${id}`,title,platform:platformLabels[0]||'',provider:'Wikidata',url:`https://www.wikidata.org/wiki/${id}`,published:date,category:'Game metadata',description:platformLabels.length>1?platformLabels.join(' · '):'',source:'magazine',tags:['Wikidata',...platformLabels],feeds:[]};
 }
 async function matches(source,q,platform){
  const fiction=source==='fiction', steam=source==='steam', fantasy=source==='fantasy', j2me=source==='j2me', retro=source==='retro', mame=source==='mame';
  const meta=await index(source), prefix=q?key(q):'';
  if((j2me||retro||mame)&&!/^[0-9a-f]{40}$/.test(meta.sourceRevision))throw Error('Invalid catalog revision');
  let shard=[];
  if(!q&&source==='world'&&platform){
   if(!/^Q[1-9][0-9]*$/.test(platform)||!Object.hasOwn(meta.platforms,platform))throw Error('Invalid platform selection');
   shard=await read(source,`platforms/${platform}/0000.json`);
   if(!Array.isArray(shard)||shard.length>400)throw Error('Platform index not available');
  }else if(prefix&&meta.keys.includes(prefix))shard=await read(source,`titles/${prefix}.json`);
  return shard.filter(([id,title,,platforms])=>(mame?/^[a-z0-9_]{1,64}:[a-z0-9_]{1,64}$/:j2me||retro?/^[0-9a-f]{24}$/:fantasy?/^(?:pico8|tic80|pyxel|pyxelpico)-[a-z0-9]{1,48}$/:steam?/^[1-9][0-9]{0,9}$/:fiction?/^[a-z0-9]{1,32}$/:/^Q[1-9][0-9]*$/).test(id)&&typeof title==='string'&&Array.isArray(platforms)&&normal(title).startsWith(q)&&(!platform||platforms.includes(platform))).map(([id,title,date,platforms,link])=>{
    if(mame){const code=platforms[0],label=meta.platforms[code]||'',url=/^[a-z0-9_]+$/.test(code)&&label?`https://github.com/mamedev/mame/blob/${meta.sourceRevision}/hash/${code}.xml`:'';return {id:`mame-${id}`,title,platform:label,provider:'MAME Software Lists',url,published:/^\d{4}$/.test(date)?date:'',category:'Preservation metadata',description:[date,link].filter(Boolean).join(' · '),source:'magazine',tags:[label,'MAME'].filter(Boolean),feeds:[]};}
    if(retro){const idPlatform=platforms[0]; const label=meta.platforms[idPlatform]||''; const url=/^[a-z0-9_-]+$/.test(idPlatform)&&label?`https://github.com/karlforshaw/opengamedb/blob/${meta.sourceRevision}/${idPlatform}.csv`:'';return {id:`opengamedb-platforms-${id}`,title,platform:label,provider:'OpenGameDB',url,published:date,category:'Title and platform metadata',description:'',source:'magazine',tags:[label,'OpenGameDB'].filter(Boolean),feeds:[]};}
    if(j2me)return {id:`libretro-j2me-${id}`,title,platform:'J2ME',provider:'Libretro Database',url:`https://github.com/libretro/libretro-database/blob/${meta.sourceRevision}/dat/Mobile%20-%20J2ME.dat`,published:'',category:'Archive title metadata',description:`${Number.isSafeInteger(link)?link:0} matching archive entries · may include software and variants`,source:'magazine',tags:['J2ME','Classic mobile'],feeds:[]};
    if(fantasy){const label=meta.platforms[platforms[0]]||'Fantasy console';const url=typeof link==='string'&&/^https:\/\/(?:www\.lexaloffle\.com|tic80\.com|github\.com|kitao\.github\.io)\//.test(link)?link:'';return {id:`fcdb-${id}`,title,platform:label,provider:'Fantasy Console Database',url,published:date,category:'Listing metadata',description:'',source:'magazine',tags:[label],feeds:[]};}
    if(fiction)return {id:`ifdb-${id}`,title,platform:'Interactive Fiction',provider:'IFDB',url:`https://ifdb.org/viewgame?id=${id}`,published:date,category:'Game metadata',description:'',source:'magazine',tags:['Interactive Fiction','IFDB'],feeds:[]};
    if(steam)return {id:`opengamedb-steam-${id}`,title,platform:'Steam',provider:'OpenGameDB',url:`https://store.steampowered.com/app/${id}/`,published:date,category:'Store listing metadata',description:'',source:'magazine',tags:['Steam','OpenGameDB'],feeds:[]};
    return worldRecord([id,title,date,platforms],meta);
   });
 }
 async function search(form,source){
  const mark=++token, q=normal(form.elements.titlePrefix.value), platform=form.elements.platform?.value||'';
  const range=yearRange();
  if(range.min!==null&&range.max!==null&&range.min>range.max){$('#worldCount').textContent='Choose a starting year no later than the ending year.';return;}
  platformBrowseState=null;
  const current=()=>mark===token&&$('#worldSearch')===form;
  allStatus=null;rows=[];
  if(q)$('#worldSummary').textContent=`Search ${source==='all'?'all catalog shelves':labels[source]||'the catalog'} by the beginning of a title.`;
  $('#worldBreakdown').textContent='';
  $('#worldDeck').replaceChildren(); $('#worldMore').hidden=true;
  if(!q&&!(source==='world'&&platform)){$('#worldCount').textContent='Type a title beginning or choose a Wikidata platform to browse.';return;}
  $('#worldCount').textContent=q?'Looking up titles…':'Browsing the selected platform’s records…';
  try{
   if(source==='all'){
    const sources=Object.keys(catalogs);
    const found=await Promise.allSettled(sources.map(name=>matches(name,q,'')));
    if(!current())return;
    const missing=sources.filter((_,i)=>found[i].status==='rejected').map(name=>labels[name]);
    if(missing.length===sources.length)throw Error('No catalog available');
    allStatus={missing};
    const lists=found.map(result=>result.status==='fulfilled'?result.value:[]);
    for(let i=0,n=Math.max(...lists.map(list=>list.length));i<n;i++)for(const list of lists)if(list[i])rows.push(list[i]);
    $('#worldBreakdown').textContent=sources.map((name,i)=>`${labels[name]}: ${found[i].status==='fulfilled'?lists[i].length.toLocaleString():'unavailable'}`).join(' · ');
   }else{
    const list=await matches(source,q,platform);
    if(!current())return;
    rows=list;
    if(!q&&source==='world'&&platform){
     const meta=await index(source), total=meta.platformCounts?.[platform];
     platformBrowseState={platform,total:Number.isSafeInteger(total)&&total>=list.length?total:null,nextPage:1,hasMore:list.length===400};
    }
   }
   if(!q&&!platformBrowseState)rows.sort((a,b)=>String(b.published||'').localeCompare(String(a.published||''))||a.title.localeCompare(b.title));
   limit=18;draw();
   if(!q)$('#worldSummary').textContent=`Browsing ${form.elements.platform.selectedOptions[0]?.textContent||'selected platform'} by source-recorded date. Dates and platform associations are Wikidata metadata, not compatibility verification.`;
   if([...q].length===1)$('#worldCount').textContent+=' Type another character to find longer titles.';
  }catch{if(current())$('#worldCount').textContent='This part of the catalog isn’t available right now. Try again online.';}
 }
 async function showRefresh(panel){
  if(!panel)return;
  if(location.protocol==='file:'){
   panel.textContent='This app has bundled catalog snapshots. Open the web edition to see the latest refresh report.';
   return;
  }
  const utc=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(s)?s.slice(0,16).replace('T',' ')+' UTC':'';
  try{
   const response=await fetch('catalog/refresh-status.json',{credentials:'omit',cache:'no-cache',signal:AbortSignal.timeout(8000)});
   if(!response.ok)throw Error();
   const report=await response.json(), date=utc(report.lastRun), automatic=utc(report.lastAutomaticRun);
   if(!date||!['schedule','workflow_dispatch'].includes(report.trigger)||!report.sources)throw Error();
   const header=document.createElement('p');
   header.textContent=`Last available report: ${date} (${report.trigger==='schedule'?'automatic':'manual'}). ${automatic?'Last recorded automatic run: '+automatic+'.':'No automatic run recorded in this report.'}`;
   const list=document.createElement('ul'), sources={feeds:'Release feeds',wikidata:'Wikidata',fantasy:'Fantasy consoles',java:'Java mobile',fiction:'Interactive fiction',opengamedb:'Steam and Console & PC',mame:'MAME software',publications:'Gaming publications'};
   const status={checked:'checked for updates',partial:'check incomplete; available updates kept',retained:'check failed; prior data kept'};
   for(const [id,label] of Object.entries(sources)){
    const item=document.createElement('li');
    item.textContent=label+': '+(Object.hasOwn(status,report.sources[id])?status[report.sources[id]]:'not reported');
    list.append(item);
   }
   const detail=document.createElement('p');detail.textContent='Selected source feeds, snapshots and curated publication metadata are checked by a GitHub Actions schedule configured for every two hours (UTC). This is not a whole-web crawl; sources may have different update cycles, and GitHub may delay or skip scheduled runs.';
   const logDetails=document.createElement('details'),logSummary=document.createElement('summary'),logPanel=document.createElement('div');
   logSummary.textContent='Recently first-seen listings';logPanel.className='quiet';logPanel.textContent='Loading the bounded source log…';logDetails.append(logSummary,logPanel);
   panel.replaceChildren(header,list,detail,logDetails);
   try{
    const logResponse=await fetch('catalog/discovery-log.json',{credentials:'omit',cache:'no-cache',signal:AbortSignal.timeout(8000)});
    if(!logResponse.ok)throw Error();
    const log=await logResponse.json(),entries=Array.isArray(log.entries)?log.entries.slice(-20).reverse():[];
    const note=document.createElement('p');note.textContent='Titles and source links only, from selected public feeds/APIs; no media or full text are copied. This bounded log is not a complete catalog of new releases.';
    const recent=document.createElement('ul');
    for(const entry of entries){
     if(!entry||typeof entry.title!=='string'||typeof entry.url!=='string'||typeof entry.firstSeen!=='string')continue;
     let href;try{href=new URL(entry.url,location.href)}catch{continue}if(href.protocol!=='https:')continue;
     const item=document.createElement('li'),anchor=document.createElement('a');anchor.href=href.href;anchor.target='_blank';anchor.rel='noopener noreferrer';anchor.textContent=entry.title;
     item.append(anchor,document.createTextNode(` — ${entry.platform||'Platform not listed'} · ${entry.provider||'source'} · added ${entry.firstSeen.slice(0,10)}`));recent.append(item);
    }
    logPanel.replaceChildren(note,recent);
    if(!entries.length)logPanel.append(document.createTextNode('No new eligible listings have been logged yet.'));
   }catch{logPanel.textContent='The source log is not available yet; the last successful catalog snapshot remains searchable.';}
  }catch{panel.textContent='A refresh report isn’t available right now. You can still search the catalog.';}
 }
 function show(panel){
  const all=panel==='all', steam=panel==='steam', fiction=panel==='fiction', fantasy=panel==='fantasy', j2me=panel==='j2me', retro=panel==='retro', mame=panel==='mame', source=all?'all':mame?'mame':retro?'retro':j2me?'j2me':steam?'steam':fiction?'fiction':fantasy?'fantasy':'world';
  ++token;rows=[];allStatus=null;
  app.innerHTML=`<section class="issue-intro"><div><p class="issue-kicker">PROBYGAMES / WORLD CATALOG</p><h1>Deep<br><em>Index.</em></h1></div><div><p id="worldSummary" aria-live="polite">Search ${all?'all catalog shelves':mame?'MAME software titles':retro?'console and PC titles':j2me?'Java mobile titles':fantasy?'fantasy-console listings':steam?'Steam listings':fiction?'interactive fiction':'Wikidata game metadata'} by the beginning of a title.</p><a class="button ghost small" href="#magazine">Back to the discovery feed</a></div></section><div class="issue-toolbar"><div class="row" aria-label="Catalog dataset"><a class="button ghost small" href="#world/all" ${all?'aria-current="page"':''}>All shelves</a><a class="button ghost small" href="#world" ${all||fiction||steam||fantasy||j2me||retro||mame?'':'aria-current="page"'}>Wikidata</a><a class="button ghost small" href="#world/fiction" ${fiction?'aria-current="page"':''}>Interactive fiction</a><a class="button ghost small" href="#world/steam" ${steam?'aria-current="page"':''}>Steam</a><a class="button ghost small" href="#world/fantasy" ${fantasy?'aria-current="page"':''}>Fantasy consoles</a><a class="button ghost small" href="#world/j2me" ${j2me?'aria-current="page"':''}>Java mobile</a><a class="button ghost small" href="#world/retro" ${retro?'aria-current="page"':''}>Console &amp; PC</a><a class="button ghost small" href="#world/mame" ${mame?'aria-current="page"':''}>MAME software</a></div><form id="worldSearch" class="row"><input name="titlePrefix" type="search" maxlength="120" aria-label="Beginning of title" placeholder="${mame?'Try Sonic':j2me?'Try Asphalt':fantasy?'Try Birds With Guns':steam?'Try Portal':fiction?'Try Zork':all?'Try Super Mario':'Try a title, or browse by platform'}"><select name="platform" aria-label="Platform" ${all||fiction||steam||j2me?'hidden disabled':''}><option value="">All linked platforms</option></select>${source==='world'?'<label class="world-year">Year from<input name="yearFrom" type="number" min="1" max="3000" inputmode="numeric" aria-label="Release year from"></label><label class="world-year">Year to<input name="yearTo" type="number" min="1" max="3000" inputmode="numeric" aria-label="Release year to"></label>':''}<label class="world-sort">Sort loaded results<select id="worldSort" aria-label="Sort loaded catalog results"><option value="source">Source order</option><option value="title">Title A–Z</option><option value="newest">Source year · newest first</option><option value="oldest">Source year · oldest first</option></select></label><label class="world-tracking">My games<select id="worldTracking" aria-label="Filter loaded results by my backlog"><option value="all">All loaded results</option><option value="saved">In my backlog</option><option value="unsaved">Not in my backlog</option><option value="want">To explore / want to read</option><option value="playing">In progress / reading</option><option value="finished">Completed / read</option><option value="paused">On hold</option></select></label><button class="button small" type="submit">Find titles</button><button class="ghost small" id="worldShare" type="button">Copy search link</button></form><p class="quiet world-sort-note">Sorting reorders the loaded results only. Year sorts use source-reported dates; undated entries stay last.</p><p class="quiet world-tracking-note">Backlog filters use your local saved titles and progress; they affect loaded results only and never appear in copied search links.</p><p id="worldShareStatus" class="quiet" role="status" aria-live="polite">Share only the public catalog query; private library details are never included.</p><input id="worldShareFallback" class="worldShareFallback" type="url" aria-label="Search link to copy" readonly hidden>${source==='world'?'<p class="quiet world-year-note">Optional release-year range. Uses only Wikidata’s recorded year; undated records are left out when a range is active. On platform browsing, the range applies to loaded records as you browse—not the entire platform catalog.</p>':''}<p id="worldCount" class="quiet" aria-live="polite">Enter a title beginning, or choose a Wikidata platform to browse.</p><p id="worldBreakdown" class="quiet" aria-live="polite"></p>${all?'<details class="issue-credit" id="worldRefresh"><summary>Catalog update status</summary><div class="quiet" id="worldRefreshReport" aria-live="polite">Loading refresh report…</div></details>':''}</div><div class="issue-deck" id="worldDeck" role="region" tabindex="0" aria-label="Swipe or scroll through catalog results"></div><div class="issue-controls row"><button id="worldMore" class="ghost small" type="button" hidden>Load more</button><a class="button ghost small" href="#backlog">Full play tracker</a></div><p class="issue-credit">${all?'Listings can overlap across shelves and include apps, demos, or variants. Counts are source matches, not unique games. See each shelf for source details and licenses.':'Source: '}${all?'':mame?'<a href="https://github.com/mamedev/mame/tree/master/hash" target="_blank" rel="noopener noreferrer">MAME Software Lists</a> (<a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>). Includes games, software and regional or media variants. Source lists are not a measure of playable games or unique titles. No ROMs, disk images or artwork.':retro?'<a href="https://github.com/karlforshaw/opengamedb" target="_blank" rel="noopener noreferrer">Karl Forshaw and OpenGameDB contributors</a> (<a href="OPENGAMEDB-LICENSE.md">MIT license</a>). Title and platform metadata; the same title may appear on several platforms or other shelves. No game files or cover art.':j2me?'<a href="https://github.com/libretro/libretro-database" target="_blank" rel="noopener noreferrer">Libretro Database and 2s / The New J2ME Software Archive Lite</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Adapted into title groups; counts can include apps, regional variants, and duplicate games. No downloads or device compatibility are implied.':fantasy?'<a href="https://github.com/hp7hao/fcdb" target="_blank" rel="noopener noreferrer">Fantasy Console Database</a>, via Lexaloffle BBS, TIC-80 community, Pyxel User Examples and PyxelPico. Titles and links only; some entries are demos or ports, and may overlap other shelves. No cartridges, game code or art are included.':steam?'<a href="https://github.com/karlforshaw/opengamedb" target="_blank" rel="noopener noreferrer">Karl Forshaw and OpenGameDB contributors</a> (<a href="OPENGAMEDB-LICENSE.md">MIT license</a>). Snapshot of listing metadata only. May overlap the other catalogs; store availability, game type, and device compatibility are not verified.':fiction?'<a href="https://www.ifarchive.org/indexes/if-archive/info/ifdb/" target="_blank" rel="noopener noreferrer">Interactive Fiction Database public export</a>. Titles and listing links only. <a href="https://ifdb.org/copyright" target="_blank" rel="noopener noreferrer">IFDB credits and rights</a>; game files and cover art aren’t included. Listings may overlap the Wikidata catalog.':'<a href="https://www.kaggle.com/datasets/kaitoland/wikidata-video-games-catalog" target="_blank" rel="noopener noreferrer">Wikidata game snapshot</a> and <a href="https://query-next.wikidata.org/" target="_blank" rel="noopener noreferrer">incremental Wikidata updates</a>, <a href="https://creativecommons.org/publicdomain/zero/1.0/" target="_blank" rel="noopener noreferrer">CC0</a>. Metadata only. Releases and platforms can be missing. This catalog is separate from New listings and from the Libretro classics; the same game might appear in both.'}</p>`;
  const form=$('#worldSearch');
  form.addEventListener('submit',event=>{event.preventDefault();void search(form,source);});
  for(const field of [form.elements.yearFrom,form.elements.yearTo].filter(Boolean))field.addEventListener('input',()=>{const range=yearRange();if(range.min!==null&&range.max!==null&&range.min>range.max){$('#worldCount').textContent='Choose a starting year no later than the ending year.';return;}$('#worldDeck').replaceChildren();limit=18;draw();});
  form.elements.platform.addEventListener('change',()=>{if(form.elements.titlePrefix.value.trim()||(source==='world'&&form.elements.platform.value))void search(form,source);else{platformBrowseState=null;rows=[];limit=0;$('#worldDeck').replaceChildren();$('#worldMore').hidden=true;$('#worldCount').textContent='Type a title beginning or choose a Wikidata platform to browse.';}});
  $('#worldShare').addEventListener('click',()=>void copySearchLink(form,source));
  $('#worldSort').addEventListener('change',()=>{const deck=$('#worldDeck');deck.replaceChildren();limit=18;draw();});
  $('#worldTracking').addEventListener('change',()=>{const deck=$('#worldDeck');deck.replaceChildren();limit=18;draw();});
  $('#worldMore').addEventListener('click',async()=>{
   const button=$('#worldMore'); if(button.disabled)return;
   button.disabled=true;
   try{
    const visible=visibleRows();
    if(platformBrowseState&&limit>=visible.length&&(Number.isSafeInteger(platformBrowseState.total)?rows.length<platformBrowseState.total:platformBrowseState.hasMore)){
     const browse=platformBrowseState, meta=await index('world'), page=await read('world',`platforms/${browse.platform}/${String(browse.nextPage).padStart(4,'0')}.json`);
     if(!Array.isArray(page)||page.length>400||browse.nextPage>999)throw Error('Platform page is invalid');
     rows.push(...page.map(row=>worldRecord(row,meta)));browse.nextPage++;browse.hasMore=page.length===400;if(!browse.hasMore)browse.total=rows.length;
     if($('#worldSort').value!=='source')$('#worldDeck').replaceChildren();
    }
    limit+=18;draw();
   }catch{ $('#worldCount').textContent='More platform records aren’t available right now. Your loaded results are still here.'; }
   finally{button.disabled=false;}
  });
  if(all){restoreSharedSearch(form,source);void showRefresh($('#worldRefreshReport'));return;}
  void index(source).then(meta=>{
   if($('#worldSearch')!==form)return;
   if(j2me){restoreSharedSearch(form,source);if(!/^[0-9a-f]{40}$/.test(meta.sourceRevision))throw Error('Invalid J2ME revision');$('#worldSummary').textContent=`${meta.count.toLocaleString()} Java mobile title groups · includes games and apps`;return;}
   if(steam){restoreSharedSearch(form,source);$('#worldSummary').textContent=`${meta.count.toLocaleString()} Steam app listings · OpenGameDB snapshot`;return;}
   if(fiction){restoreSharedSearch(form,source);$('#worldSummary').textContent=`${meta.count.toLocaleString()} interactive fiction listings · IFDB snapshot${typeof meta.date==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(meta.date)?`, ${meta.date}`:''}`;return;}
   const opts=Object.entries(meta.platforms).filter(([,label])=>label).sort((a,b)=>a[1].localeCompare(b[1]));
   for(const [id,label] of opts)form.elements.platform.add(new Option(label,id));
   restoreSharedSearch(form,source);
   if(mame){if(!/^[0-9a-f]{40}$/.test(meta.sourceRevision))throw Error('Invalid MAME revision');$('#worldSummary').textContent=`${meta.count.toLocaleString()} software entries across ${opts.length.toLocaleString()} MAME lists · includes games, apps and variants`;return;}
   if(retro){$('#worldSummary').textContent=`${meta.count.toLocaleString()} title/platform groups across ${opts.length} source platforms · OpenGameDB snapshot`;return;}
   if(fantasy){const dates=Object.values(meta.sources).map(s=>s.built).sort();$('#worldSummary').textContent=`${meta.count.toLocaleString()} fantasy-console listings · source builds ${dates[0]} to ${dates.at(-1)}`;return;}
   const updated=typeof meta.latestEditWindowEnd==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(meta.latestEditWindowEnd);
   $('#worldSummary').textContent=`${meta.count.toLocaleString()} searchable game records · ${updated?`Wikidata edit windows processed through ${meta.latestEditWindowEnd.slice(0,16).replace('T',' ')} UTC`:'Wikidata snapshot, October 30, 2026 (JST)'}`;
  }).catch(()=>{if($('#worldSearch')===form)$('#worldSummary').textContent='The index couldn’t load. Try again online.';});
 }
  document.addEventListener('change',event=>{
   if(!event.target.matches('[data-issue-track]')||!$('#worldTracking')||$('#worldTracking').value==='all')return;
   const deck=$('#worldDeck');deck.replaceChildren();limit=18;draw();
  });
 async function platformIndex(){
  const meta=await index('world');
  const labels=meta.platforms&&typeof meta.platforms==='object'?meta.platforms:{};
  const counts=meta.platformCounts&&typeof meta.platformCounts==='object'?meta.platformCounts:{};
  const items=Object.entries(labels).filter(([qid,label])=>/^Q[1-9][0-9]*$/.test(qid)&&typeof label==='string'&&label.trim()).map(([qid,label])=>({id:qid,label:label.trim(),count:Number.isSafeInteger(counts[qid])&&counts[qid]>=0?counts[qid]:null}));
  const snapshot=typeof meta.latestEditWindowEnd==='string'&&/^\d{4}-\d{2}-\d{2}T/.test(meta.latestEditWindowEnd)?meta.latestEditWindowEnd.slice(0,10):typeof meta.date==='string'?meta.date:'';
  return {items,totalGames:Number.isSafeInteger(meta.count)?meta.count:null,snapshot};
 }
 return {show,platformIndex};
})();
