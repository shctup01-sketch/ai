// Retires the worker of the page that used to stand at the front door: it drops that page's stored files and removes itself.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('dino-pixel-')).map(k => caches.delete(k))))
    .then(() => self.registration.unregister())));
