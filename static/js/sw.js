// VisionCaption AI - Service Worker (PWA Offline Shell)
const CACHE_NAME = 'visioncaption-v6';
const STATIC_ASSETS = [
  '/offline/',
  '/static/css/theme.css',
  '/static/css/dashboard.css',
  '/static/css/upload.css',
  '/static/css/history.css',
  '/static/js/main.js',
  '/static/js/upload.js',
  '/static/manifest.json',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(STATIC_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  // Never cache live API, status polling, uploads, exports, or admin
  if (
    url.pathname.startsWith('/api/') ||
    url.pathname.startsWith('/ajax/') ||
    url.pathname.startsWith('/export/') ||
    url.pathname.startsWith('/admin/') ||
    url.pathname.startsWith('/delete/') ||
    url.pathname.startsWith('/restore/') ||
    url.pathname.startsWith('/media/')
  ) {
    return;
  }

  // Static assets: cache-first with background refresh
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const network = fetch(req).then((resp) => {
          if (resp && resp.ok) {
            const copy = resp.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return resp;
        }).catch(() => cached);
        return cached || network;
      })
    );
    return;
  }

  // HTML navigations: network-first, fall back to offline page
  if (req.headers.get('accept')?.includes('text/html')) {
    event.respondWith(
      fetch(req).catch(() => caches.match('/offline/'))
    );
  }
});
