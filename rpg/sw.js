'use strict';






const C = 'draen-files-1', HASH = /[?&]v=([0-9a-f]{10})(?:&|$)/, SCOPE = new URL('./', self.location.href).pathname;
let store = null; const open = () => store || (store = caches.open(C).catch(e => { store = null; throw e; }));
const put = (q, r) => { if (r && r.status === 200 && r.type === 'basic') { const c = r.clone(); open().then(k => k.put(q, c)).catch(() => {}); } return r; };
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('draen-') && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const q = e.request; if (q.method !== 'GET' || q.headers.has('range') || q.headers.has('x-keep') || q.headers.has('authorization') || q.cache === 'no-store') return;    
  const u = new URL(q.url); if (u.origin !== self.location.origin || !u.pathname.startsWith(SCOPE) || u.searchParams.has('nc') || /\/api\//.test(u.pathname)) return;
  if (HASH.test(u.search)) { e.respondWith(open().then(k => k.match(q)).catch(() => null).then(h => h || fetch(q).then(r => put(q, r)))); return; }
  const nav = q.mode === 'navigate';
  e.respondWith(fetch(q.url, { cache: 'no-cache', credentials: 'same-origin' }).then(r => put(nav ? SCOPE : q, r), () => open().then(k => k.match(nav ? SCOPE : q)).then(h => h || Response.error())));
});
self.addEventListener('message', e => { const d = e.data || {}; if (d.t !== 'keep' || !Array.isArray(d.v) || !d.v.length) return; const ok = new Set(d.v);
  e.waitUntil(open().then(k => k.keys().then(rs => Promise.all(rs.map(r => { const m = HASH.exec(new URL(r.url).search), n = /[?&]v=(\d+)(?:&|$)/.exec(r.url);
    return (m && !ok.has(m[1])) || (n && +n[1] !== d.V) ? k.delete(r) : 0;     })))).catch(() => {})); });
