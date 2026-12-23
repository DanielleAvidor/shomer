// Lets the installed app open and check messages without a connection.
// It only stores this site's own files. It never stores a message and never makes a request to another site.
const CACHE = "shomer-v2"; // bump when the Pyodide version changes, so installed apps drop the old runtime
const HEAVY = /\/(pyodide|fonts|img)\//; // large and rarely changing: serve from the cache first

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin) return;
  const nav = req.mode === "navigate";
  const key = nav ? new Request(url.origin + url.pathname) : req; // a shared message in ?text= must not be used as a cache key
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    if (!nav && HEAVY.test(url.pathname)) {
      const hit = await cache.match(key);
      if (hit) return hit;
    }
    try {
      const res = await fetch(req);
      if (res.ok) cache.put(key, res.clone());
      return res;
    } catch (err) {
      const hit = await cache.match(key);
      if (hit) return hit;
      throw err;
    }
  })());
});
