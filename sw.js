/* Khutbas offline cache.
   Cache-first so the page opens instantly with no signal; each open also
   refreshes the cache in the background, so edits show up on the next open. */
var CACHE = "khutbas-v10";
var PRECACHE = [
  "./", "./index.html",
  "./15/", "./15/index.html", "./15/manifest.webmanifest",
  "./15/icon-180.png", "./15/icon-512.png",
  "./52/", "./52/index.html", "./52/manifest.webmanifest",
  "./52/icon-180.png", "./52/icon-512.png",
  "./53/", "./53/index.html", "./53/manifest.webmanifest",
  "./53/icon-180.png", "./53/icon-512.png",
  "./51/", "./51/index.html", "./51/manifest.webmanifest",
  "./51/icon-180.png", "./51/icon-512.png",
  "./06/", "./06/index.html", "./06/manifest.webmanifest",
  "./06/icon-180.png", "./06/icon-512.png"
];

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(PRECACHE); }));
  self.skipWaiting();
});

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  e.respondWith(caches.open(CACHE).then(function (c) {
    return c.match(req, { ignoreSearch: true }).then(function (hit) {
      var fresh = fetch(req).then(function (res) {
        if (res && res.ok) c.put(req, res.clone());
        return res;
      }).catch(function () { return hit; });
      return hit || fresh;
    });
  }));
});
