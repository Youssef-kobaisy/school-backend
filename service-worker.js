const CACHE_NAME = "school-affairs-shell-v1";
const APP_SHELL = [
  "/",
  "/manifest.webmanifest",
  "/assets/logo.png",
  "/assets/app-icon-192.png",
  "/assets/app-icon-512.png"
];
const CACHEABLE_ASSETS = new Set([
  "/manifest.webmanifest",
  "/assets/logo.png",
  "/assets/app-icon-192.png",
  "/assets/app-icon-512.png"
]);

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(APP_SHELL);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const cacheKeys = await caches.keys();
    await Promise.all(cacheKeys
      .filter(key => key.startsWith("school-affairs-shell-") && key !== CACHE_NAME)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate" && url.pathname === "/") {
    event.respondWith((async () => {
      try {
        const response = await fetch(request);
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put("/", response.clone());
        }
        return response;
      } catch (error) {
        const cachedPage = await caches.match("/");
        if (cachedPage) return cachedPage;
        throw error;
      }
    })());
    return;
  }

  if (CACHEABLE_ASSETS.has(url.pathname)) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const cachedAsset = await cache.match(request);
      if (cachedAsset) return cachedAsset;

      const response = await fetch(request);
      if (response.ok) await cache.put(request, response.clone());
      return response;
    })());
  }
});
