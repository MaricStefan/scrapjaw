// Scrapjaw service worker: lets the game install and run offline.
// The game page is network-first (updates arrive when online); the pinned three.js and the fonts are cache-first.
// Bump VERSION when this file's caching rules change.
const VERSION='scrapjaw-v4';
const CORE=['./','./index.html','./manifest.webmanifest','./icons/icon-192.png','./icons/icon-512.png','./icons/maskable-512.png','https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'];

self.addEventListener('install',e=>{
  e.waitUntil(caches.open(VERSION).then(c=>c.addAll(CORE.map(u=>new Request(u,{mode:u.startsWith('http')?'cors':'same-origin'})))).then(()=>self.skipWaiting()));
});
self.addEventListener('activate',e=>{
  e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==VERSION).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));
});
self.addEventListener('fetch',e=>{
  const req=e.request;if(req.method!=='GET')return;
  const url=new URL(req.url);
  const page=req.mode==='navigate'||(url.origin===location.origin&&/(\/|\.html|\.webmanifest)$/.test(url.pathname));
  if(page){ // network first, fall back to the cached copy
    e.respondWith(fetch(req).then(r=>{if(r.ok){const c=r.clone();e.waitUntil(caches.open(VERSION).then(ca=>ca.put(url.origin+url.pathname,c)));}return r;}) // stored without ?app=3, so the offline copy is always the newest one
      .catch(()=>caches.match(req,{ignoreSearch:true}).then(r=>r||caches.match('./index.html'))));
    return;
  }
  if(url.origin===location.origin&&/\/music\/.*\.mp3$/.test(url.pathname)){ // music: cache first, stored when first played. A changed track gets a new file name
    e.respondWith(caches.match(req).then(hit=>hit||fetch(req).then(r=>{if(r.status===200){const c=r.clone();e.waitUntil(caches.open(VERSION).then(ca=>ca.put(req,c)));}return r;})));
    return;
  }
  if(/cdnjs\.cloudflare\.com|fonts\.googleapis\.com|fonts\.gstatic\.com/.test(url.host)){ // cache first
    e.respondWith(caches.match(req).then(hit=>hit||fetch(req).then(r=>{if(r.ok||r.type==='opaque'){const c=r.clone();caches.open(VERSION).then(ca=>ca.put(req,c));}return r;})));
  }
});
