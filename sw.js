/* NameSift app service worker. Registered only inside the NameSift phone app
   (web/app.js), never on the public website. Pages load from the network first and
   fall back to a saved copy, so the Library and Ruled out pages (and the names saved
   on the phone) still open without a connection. API calls are never cached. */
const VERSION = 'bs-app-v5';
const PAGES = ['/', '/library', '/rejected', '/pricing', '/login', '/restore', '/search', '/settings', '/industries', '/states', '/guides', '/sample-report', '/help'];
const ASSETS = ['/web/site.css', '/web/results.css', '/web/app.css', '/web/site.js', '/web/app.js', '/web/results.js',
  '/web/library.js', '/web/rejected.js', '/web/check.js', '/web/login.js', '/web/data.js', '/web/content.json', '/web/search.js', '/web/settings.js', '/web/sample.js', '/assets/namesift-mark.svg', '/assets/namesift-logo-dark.svg',
  '/web/icons/icon-192.png', '/web/icon.svg', '/favicon.ico', '/assets/fonts/outfit-latin-600-normal.woff2', '/assets/fonts/outfit-latin-700-normal.woff2', '/assets/fonts/outfit-latin-800-normal.woff2'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => Promise.allSettled(PAGES.concat(ASSETS).map(u => c.add(new Request(u, { cache: 'reload' }))))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

function timeout(ms) { return new Promise((_, no) => setTimeout(() => no(new Error('timeout')), ms)); }

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/download/')) return;

  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      const cache = await caches.open(VERSION);
      try {
        const res = await Promise.race([fetch(req), timeout(6000)]);
        if (res && res.ok && res.type === 'basic') cache.put(url.pathname, res.clone());
        return res;
      } catch (_) {
        return (await cache.match(url.pathname)) || (await cache.match('/library')) || Response.error();
      }
    })());
    return;
  }

  if (url.pathname.startsWith('/web/') || url.pathname.startsWith('/assets/') || url.pathname === '/favicon.ico') {
    e.respondWith((async () => {
      const cache = await caches.open(VERSION);
      const hit = await cache.match(req);
      const fresh = fetch(req).then(res => { if (res && res.ok) cache.put(req, res.clone()); return res; }).catch(() => null);
      return hit || (await fresh) || Response.error();
    })());
  }
});
