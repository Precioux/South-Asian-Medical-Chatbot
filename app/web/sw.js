/* Service worker: keeps the app itself on the phone so it opens without a connection.
   - the app's own files: served from the phone, refreshed from the server when it answers
   - offline answer packs (offline/pack-<lang>.json) and the bank's vectors (offline/vec-<lang>.bin, vecx-<lang>.bin): kept in the
     "fg-packs" cache by the app, served from there
   - the search model (models/..., vendor/transformers/...): kept in the "fg-model" cache by the app (Settings)
   - fonts: kept after the first download
   - /api/*: always live (answers are never cached) */
const VERSION = "0.8.4";
const SHELL = "fg-shell-" + VERSION, FONTS = "fg-fonts", PACKS = "fg-packs", MODEL = "fg-model";
const FILES = ["./", "index.html", "css/app.css", "js/i18n.js", "js/app.js", "js/offline-engine.js", "js/embed-worker.js", "manifest.webmanifest",
  "offline/index.json", "icons/icon-192.png", "icons/icon-512.png", "icons/maskable-192.png", "icons/apple-touch-icon.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((ks) => Promise.all(ks.filter((k) => k.startsWith("fg-shell-") && k !== SHELL).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("message", (e) => { if (e.data === "claim") e.waitUntil(self.clients.claim()); });
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const same = url.origin === self.location.origin;
  if (same && url.pathname.includes("/api/")) return;                       // live answers only
  if (same && /\/(models|vendor)\//.test(url.pathname)) {                    // the search model on the phone, else the network
    e.respondWith(caches.open(MODEL).then((c) => c.match(url.origin + url.pathname)).then((hit) => hit || fetch(req)));
    return;
  }
  if (same && /\/offline\/(pack-[a-z]+\.json|vecx?-[a-z]+\.bin)$/.test(url.pathname)) {
    // a download asks for one version (?v=...): always from the server, else an update would get the old copy back;
    // without a version: the pack on the phone, else the network
    if (url.search) { e.respondWith(fetch(req).catch(() => caches.open(PACKS).then((c) => c.match(url.origin + url.pathname)).then((hit) => hit || Response.error()))); return; }
    e.respondWith(caches.open(PACKS).then((c) => c.match(url.origin + url.pathname)).then((hit) => hit || fetch(req)));
    return;
  }
  if (same && /\/offline\/index\.json$/.test(url.pathname)) {                 // which packs are current: the server first
    e.respondWith(fetch(req).then((r) => { if (r.ok) caches.open(SHELL).then((c) => c.put(url.origin + url.pathname, r.clone())); return r; })
      .catch(() => caches.match(url.origin + url.pathname, { ignoreSearch: true }).then((hit) => hit || Response.error())));
    return;
  }
  if (url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com") {
    e.respondWith(caches.open(FONTS).then((c) => c.match(req).then((hit) => hit || fetch(req).then((r) => { c.put(req, r.clone()); return r; }))));
    return;
  }
  if (!same) return;
  // the app's own files: from the phone at once, refreshed in the background when the server answers
  e.respondWith(caches.match(req, { ignoreSearch: true }).then((hit) => {
    const net = fetch(req).then((r) => {
      if (r.ok) caches.open(SHELL).then((c) => c.put(req, r.clone()));
      return r;
    }).catch(() => hit || (req.mode === "navigate" ? caches.match("index.html") : Response.error()));
    return hit || net;
  }));
});
