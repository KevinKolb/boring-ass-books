// Minimal service worker: makes the site installable. Pages load from the network and fall back to the last copy when offline.
const C="bab-shell-v2";
self.addEventListener("install",e=>{self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(self.clients.claim())});
self.addEventListener("fetch",e=>{
  const r=e.request;
  if(r.method!=="GET"||r.mode!=="navigate"||new URL(r.url).pathname!=="/")return; // only the home page is the offline shell (book share pages redirect to it)
  e.respondWith(fetch(r).then(res=>{const c=res.clone();caches.open(C).then(k=>k.put("./",c));return res}).catch(()=>caches.match("./").then(m=>m||Response.error())));
});
