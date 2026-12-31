// Lets the website install as an app and open even on a weak connection.
// Pages and styles come from the cache first; anything under /api always
// goes to the server, because answers and progress must be fresh.

const CACHE = "didi-v10";
const SHELL = [
  "/",
  "/static/style.css?v=10",
  "/static/i18n.js?v=9",
  "/static/app.js?v=9",
  "/static/call.js?v=9",
  "/static/chat.js?v=9",
  "/static/business.js?v=9",
  "/static/progress.js?v=10",
  "/static/didi.svg",
  "/static/icons/icon-192.png",
];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api") || url.pathname.startsWith("/voice") || url.pathname.startsWith("/admin")) return;

  // network first for the page itself, so updates show up; cache as a fallback
  if (url.pathname === "/") {
    event.respondWith(
      fetch(event.request)
        .then(res => {
          caches.open(CACHE).then(cache => cache.put("/", res.clone()));
          return res;
        })
        .catch(() => caches.match("/"))
    );
    return;
  }
  event.respondWith(caches.match(event.request).then(hit => hit || fetch(event.request)));
});
