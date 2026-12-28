'use strict';
// DRAEN: the game's files are kept on the device, so the next visit only downloads what changed.
//  - A file whose address carries the hash of its bytes (?v=<10 hex>, written by tools/build/rpgpack.py) never changes under that address:
//    it is answered from the device, and fetched once if it is not there yet.
//  - Everything else (the page itself, pak.json, files with a build number) is asked from the server first, so an update is seen at once;
//    the kept copy only answers when the network does not (no signal).
//  - The page tells which hashes the current build uses ('keep'); files of older builds are thrown away, so the store does not grow.
const C = 'draen-files-1', HASH = /[?&]v=([0-9a-f]{10})(?:&|$)/, SCOPE = new URL('./', self.location.href).pathname;
let store = null; const open = () => store || (store = caches.open(C).catch(e => { store = null; throw e; }));
const put = (q, r) => { if (r && r.status === 200 && r.type === 'basic') { const c = r.clone(); open().then(k => k.put(q, c)).catch(() => {}); } return r; };
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('draen-') && k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const q = e.request; if (q.method !== 'GET' || q.headers.has('range') || q.headers.has('x-keep') || q.headers.has('authorization') || q.cache === 'no-store') return;   /* nothing sent with a login is ever kept */
  const u = new URL(q.url); if (u.origin !== self.location.origin || !u.pathname.startsWith(SCOPE) || u.searchParams.has('nc') || /\/api\//.test(u.pathname)) return;
  if (HASH.test(u.search)) { e.respondWith(open().then(k => k.match(q)).catch(() => null).then(h => h || fetch(q).then(r => put(q, r)))); return; }
  const nav = q.mode === 'navigate';
  e.respondWith(fetch(q.url, { cache: 'no-cache', credentials: 'same-origin' }).then(r => put(nav ? SCOPE : q, r), () => open().then(k => k.match(nav ? SCOPE : q)).then(h => h || Response.error())));
});
self.addEventListener('message', e => { const d = e.data || {}; if (d.t !== 'keep' || !Array.isArray(d.v) || !d.v.length) return; const ok = new Set(d.v);
  e.waitUntil(open().then(k => k.keys().then(rs => Promise.all(rs.map(r => { const m = HASH.exec(new URL(r.url).search), n = /[?&]v=(\d+)(?:&|$)/.exec(r.url);
    return (m && !ok.has(m[1])) || (n && +n[1] !== d.V) ? k.delete(r) : 0;   /* a build number in the address (pak.json, pre.json, codex.js): only the current build's stays */ })))).catch(() => {})); });
