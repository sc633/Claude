// Service worker: guarda os arquivos do app para funcionar offline.
// Ao mudar qualquer arquivo, aumente CACHE_VERSION para os aparelhos baixarem a versão nova.

const CACHE_VERSION = 'treino-v2';
const ASSETS = [
  './', './index.html', './manifest.webmanifest', './icons/icon.svg', './css/styles.css',
  './js/app.js', './js/core/dates.js', './js/core/stats.js', './js/core/store.js',
  './js/data/exercises.js', './js/data/library-extra.js', './js/data/workouts.js', './js/ui/dom.js', './js/ui/components.js',
  './js/ui/views/today.js', './js/ui/views/player.js', './js/ui/views/calendar.js',
  './js/ui/views/log.js', './js/ui/views/library.js', './js/ui/views/progress.js',
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE_VERSION).then((cache) => cache.addAll(ASSETS)));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((k) => k !== CACHE_VERSION).map((k) => caches.delete(k)),
  )));
  self.clients.claim();
});

// Rede primeiro (pega atualizações), cache como reserva offline.
self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(
    fetch(request)
      .then((response) => {
        const copy = response.clone();
        caches.open(CACHE_VERSION).then((cache) => cache.put(request, copy));
        return response;
      })
      .catch(() => caches.match(request).then((hit) => hit ?? caches.match('./index.html'))),
  );
});
