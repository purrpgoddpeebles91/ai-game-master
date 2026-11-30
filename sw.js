const CACHE='agm-shell-v111';
const ASSETS=['./','index.html','style.css','app.js','advanced-search.js','saved-searches.js','coverage.js','react-shell.js','pwa.js','icon.svg','icon-192.png','icon-512.png','orbit.svg','manifest.webmanifest','snapshot.json','magazine.css','magazine-data.js','magazine.js','feedback.js','world-catalog.js','CATALOG-NOTICE.md'];
self.addEventListener('install',event=>event.waitUntil((async()=>{
  const cache=await caches.open(CACHE);
  await cache.addAll(ASSETS.map(path=>new Request(path,{cache:'reload'})));
  await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  const names=await caches.keys();
  await Promise.all(names.filter(name=>name.startsWith('agm-shell-')&&name!==CACHE).map(name=>caches.delete(name)));
  await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET')return;
  const url=new URL(request.url), scope=new URL(self.registration.scope);
  if(url.origin!==scope.origin||!url.pathname.startsWith(scope.pathname))return;
  const relative=url.pathname.slice(scope.pathname.length);
  const metadata=/^catalog\/(?:refresh-status|discovery-log|index|[0-9a-f])\.json$/.test(relative);
  const world=/^catalog\/(?:world-2026-10-30|ifdb-2026-09-01|opengamedb-steam|opengamedb-platforms|mame-software|fcdb|libretro-j2me)\/(?:index|titles\/[a-f0-9]+(?:-[a-f0-9]+)?|platforms\/Q[1-9][0-9]*\/[0-9]{4})\.json$/.test(relative);
  if(!ASSETS.includes(relative)&&!metadata&&!world&&request.mode!=='navigate')return;
  event.respondWith((async()=>{
    const cache=await caches.open(CACHE);
    try{
      const response=await fetch(request);
      if(!response.ok)throw new Error('Network response unavailable');
      if(world&&response.headers.get('content-type')?.includes('json')){
        try{
          await cache.put(request,response.clone());
          const keys=await cache.keys();
          const lookups=keys.filter(k=>new URL(k.url).pathname.includes('/titles/'));
          const platformLookups=keys.filter(k=>new URL(k.url).pathname.includes('/platforms/'));
          await Promise.all([...lookups.slice(0,Math.max(0,lookups.length-16)),...platformLookups.slice(0,Math.max(0,platformLookups.length-8))].map(k=>cache.delete(k)));
        }catch{}
      }
      if((metadata||relative==='snapshot.json')&&response.headers.get('content-type')?.includes('json')){
        try{await cache.put(request,response.clone())}catch{}
      }
      return response;
    }catch{
      return (await cache.match(request))||(request.mode==='navigate'&&await cache.match('index.html'))||Response.error();
    }
  })());
});
