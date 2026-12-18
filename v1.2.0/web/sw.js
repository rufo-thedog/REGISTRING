// Guarda la interfaz para abrirla sin red. Nunca cachea la API ni respuestas de error.
// Para publicar una versión nueva basta con cambiar VERSION: la caché antigua se borra al activarse
// y la página se recarga sola cuando el nuevo service worker toma el control.
const VERSION = "1.2.0";
const CACHE = "registring-v" + VERSION;
const BASE = ["./", "index.html", "css/styles.css", "js/main.js", "js/api.js", "js/libro.js", "js/calculo.js", "js/resumen.js", "js/objetivo.js", "js/validation.js", "manifest.webmanifest", "icons/icon-192.png"];
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(BASE)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/")) return;
  e.respondWith(fetch(e.request).then((r) => { if (r.ok) { const copia = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copia)); } return r; }).catch(() => caches.match(e.request)));
});
