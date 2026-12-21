/* Kalpagráfica Story Reader Service Worker (v1)
   - App shell & static assets (CSS, JS, fonts, icons, images, audio): Cache-First after first visit
   - HTML pages & catalog.json: Stale-While-Revalidate so new stories appear immediately
*/
const CACHE_NAME = "kalpa-reader-v1";
const PRECACHE_URLS = [
  "/",
  "/en/",
  "/main.css",
  "/js/reader.js",
  "/js/pwa.js",
  "/js/commerce.js",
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

  // Never cache range-byte audio streams awkwardly; pass through unless normal GET
  if (req.headers.has("range")) return;

  const isHtmlOrCatalog =
    req.mode === "navigate" ||
    url.pathname.endsWith(".html") ||
    url.pathname.endsWith("/") ||
    url.pathname === "/catalog.json";

  if (isHtmlOrCatalog) {
    event.respondWith(
      caches.open(CACHE_NAME).then((cache) =>
        fetch(req)
          .then((res) => {
            if (res.ok) cache.put(req, res.clone());
            return res;
          })
          .catch(() => cache.match(req))
      )
    );
    return;
  }

  // Cache-first for static assets (images, fonts, CSS, JS, audio)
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
