/* يلا روسي — service worker
   - الصفحات: الشبكة الأول، والكاش لو النت وقع.
   - الصوت: الكاش الأول، عشان يشتغل من غير نت بعد أول تشغيل.
   - ملفات الواجهة والخطوط: قديم-مع-تجديد في الخلفية.
   لا يلمس أي طلب بره الموقع (الإعلانات والتحليلات بتعدي زي ما هي).
*/
var VERSION = 'yr-v1.0.14';
var CORE = 'yr-core-' + VERSION;
var PAGES = 'yr-pages-' + VERSION;
var ASSETS = 'yr-assets-' + VERSION;
var AUDIO = 'yr-audio';

var CORE_FILES = [
  '/',
  '/offline',
  '/pronounce',
  '/app',
  '/manifest.webmanifest',
  '/assets/style.css',
  '/assets/pwa.css',
  '/assets/pwa.js',
  '/assets/app.js',
  '/assets/audio.js',
  '/assets/fonts/cairo-arabic.woff2',
  '/assets/fonts/cairo-latin.woff2',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
  '/data/phrases.json',
  '/data/packs.json',
  '/data/search-index.json',
  '/assets/search.js',
  '/assets/search.css',
  '/assets/quiz.js',
  '/assets/quiz.css',
  '/assets/path.css',
  '/assets/progress.css',
  '/assets/progress.js',
  '/7-days',
  '/7-days/day-1',
  '/7-days/day-2',
  '/7-days/day-3',
  '/7-days/day-4',
  '/7-days/day-5',
  '/7-days/day-6',
  '/7-days/day-7',
  '/7-days/day-8',
  '/7-days/day-9',
  '/7-days/day-10',
  '/library',
  '/assets/library.css',
  '/listen',
  '/data/audio-map.json'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CORE).then(function (c) {
      return Promise.allSettled(CORE_FILES.map(function (u) {
        return c.add(new Request(u, { cache: 'reload' }));
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k !== CORE && k !== PAGES && k !== ASSETS && k !== AUDIO) return caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

function navHandler(req) {
  return caches.open(PAGES).then(function (cache) {
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, 4500);
    return fetch(req, { signal: ctrl.signal }).then(function (res) {
      clearTimeout(timer);
      if (res && res.ok && res.type === 'basic') cache.put(req, res.clone());
      return res;
    }).catch(function () {
      clearTimeout(timer);
      return cache.match(req, { ignoreSearch: true })
        .then(function (hit) { return hit || caches.match(req, { ignoreSearch: true }); })
        .then(function (hit) { return hit || caches.open(CORE).then(function (c) { return c.match('/offline'); }); })
        .then(function (hit) {
          return hit || new Response('<!doctype html><meta charset="utf-8"><p style="font-family:sans-serif;padding:2rem">إنت أوفلاين والصفحة دي مش متحمّلة.</p>', { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
        });
    });
  });
}

function cacheFirst(req, name) {
  return caches.open(name).then(function (c) {
    return c.match(req).then(function (hit) {
      return hit || fetch(req).then(function (res) {
        if (res && res.ok) c.put(req, res.clone());
        return res;
      });
    });
  });
}

function staleWhileRevalidate(req, name) {
  return caches.open(name).then(function (c) {
    return c.match(req).then(function (hit) {
      var net = fetch(req).then(function (res) {
        if (res && res.ok) c.put(req, res.clone());
        return res;
      }).catch(function () { return hit; });
      return hit || net;
    });
  });
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname === '/sw.js') return;
  if (req.mode === 'navigate') { e.respondWith(navHandler(req)); return; }
  if (url.pathname.indexOf('/audio/') === 0) { e.respondWith(cacheFirst(req, AUDIO)); return; }
  if (/\/(assets|icons|data)\//.test(url.pathname)) { e.respondWith(staleWhileRevalidate(req, ASSETS)); return; }
  e.respondWith(staleWhileRevalidate(req, ASSETS));
});

/* ---- حِزم الأوفلاين ---- */
var chain = Promise.resolve();

function post(client, msg) {
  if (client) client.postMessage(msg);
}

function cacheFor(u) {
  return u.indexOf('/audio/') === 0 ? AUDIO : PAGES;
}

function packRun(urls, client) {
  var total = urls.length, done = 0, failed = 0, i = 0;
  var opened = {};
  function open(name) {
    if (!opened[name]) opened[name] = caches.open(name);
    return opened[name];
  }
  function worker() {
    if (i >= urls.length) return Promise.resolve();
    var u = urls[i++];
    return open(cacheFor(u)).then(function (cache) {
      return cache.match(u).then(function (hit) {
        if (hit) { done++; return; }
        return cache.add(new Request(u, { cache: 'reload' }))
          .then(function () { done++; })
          .catch(function () { failed++; });
      });
    }).then(function () {
      if ((done + failed) % 6 === 0) post(client, { type: 'PACK_PROGRESS', done: done, failed: failed, total: total });
      return worker();
    });
  }
  var lanes = [];
  for (var k = 0; k < 5; k++) lanes.push(worker());
  return Promise.all(lanes).then(function () {
    post(client, { type: 'PACK_DONE', done: done, failed: failed, total: total });
  });
}

function packStatus(urls, client) {
  var have = 0;
  return Promise.all(urls.map(function (u) {
    return caches.open(cacheFor(u)).then(function (c) { return c.match(u); })
      .then(function (hit) { if (hit) have++; });
  })).then(function () {
    post(client, { type: 'PACK_STATUS', have: have, total: urls.length });
  });
}

self.addEventListener('message', function (e) {
  var d = e.data || {};
  var client = e.source;
  if (d.type === 'SKIP_WAITING') { self.skipWaiting(); return; }
  if (d.type === 'PACK' && Array.isArray(d.urls)) {
    chain = chain.then(function () { return packRun(d.urls, client); });
    e.waitUntil(chain);
    return;
  }
  if (d.type === 'PACK_STATUS' && Array.isArray(d.urls)) {
    e.waitUntil(packStatus(d.urls, client));
  }
});
