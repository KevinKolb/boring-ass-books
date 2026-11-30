// Minimal service worker: makes the site installable. Pages load from the network and fall back to the last copy when offline.
const C="bab-shell-v1";
self.addEventListener("install",e=>{self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(self.clients.claim())});
self.addEventListener("fetch",e=>{
  const r=e.request;
  if(r.method!=="GET"||r.mode!=="navigate")return;
  e.respondWith(fetch(r).then(res=>{const c=res.clone();caches.open(C).then(k=>k.put("./",c));return res}).catch(()=>caches.match("./").then(m=>m||Response.error())));
});
