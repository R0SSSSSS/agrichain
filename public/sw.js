const tag='etabo-shell-v1';
const files=['/offline.html','/static/mark.svg','/icons/icon-192.png','/icons/icon-512.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(tag).then(c=>c.addAll(files)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(list=>Promise.all(
  list.filter(k=>k.startsWith('etabo-shell-')&&k!==tag).map(k=>caches.delete(k))
)).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
  const r=event.request, url=new URL(r.url);
  if(r.method!=='GET'||url.origin!==self.location.origin)return;
  if(r.mode==='navigate')event.respondWith(fetch(r).catch(()=>caches.match('/offline.html')));
  else if(files.includes(url.pathname))event.respondWith(caches.match(r).then(hit=>hit||fetch(r)));
});
