// Minimal service worker: makes the site installable. API calls and music always go to the network.
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const u = new URL(e.request.url);
  if (u.pathname.startsWith('/api/') || u.pathname === '/music.mp3') return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
