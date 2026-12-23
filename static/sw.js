/* PepaGold · Editorial Kalpagráfica Service Worker (v2)
   - HTML, CSS, JS, and catalog.json: Network-First with offline cache fallback so deploys update immediately
   - Static media (images, fonts, icons, audio, PDFs): Cache-First after first load
*/
const CACHE_NAME = "pepagold-v14";
const PRECACHE_URLS = [
  "/",
  "/en/",
  "/main.css?v=14",
  "/js/reader.js?v=12",
  "/js/pwa.js?v=12",
  "/js/commerce.js?v=7",
  "/js/mindy_lab.js?v=11",
  "/js/mindy_lab_en.js?v=11",
  "/js/vendor/three.module.min.js",
  "/js/papercraft/popup_book_3d.js?v=14",
  "/catalog.json",
  "/icons/icon-192.png",
  "/icons/icon-512.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS).catch(() => {}))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never intercept byte-range audio/video streams
  if (req.headers.has("range")) return;

  const isAppShellOrData =
    req.mode === "navigate" ||
    url.pathname.endsWith(".html") ||
    url.pathname.endsWith("/") ||
    url.pathname.endsWith(".css") ||
    url.pathname.endsWith(".js") ||
    url.pathname === "/catalog.json" ||
    url.pathname === "/data/mindy-deck.json";

  if (isAppShellOrData) {
    event.respondWith(
      caches.open(CACHE_NAME).then((cache) =>
        fetch(req)
          .then((res) => {
            if (res.ok && res.status === 200) cache.put(req, res.clone());
            return res;
          })
          .catch(() => cache.match(req))
      )
    );
    return;
  }

  // Cache-first for static media (images, fonts, icons, audio, PDFs)
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((res) => {
        if (res.ok && res.status === 200) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }
        return res;
      });
    })
  );
});
