// offline support: site files network-first; Qur'an data, recitation and fonts cache-first
const SITE = 'mk-site', QURAN = 'mk-quran';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(SITE).then(c => c.addAll(['./', 'index.html'])).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

async function slice(req, res) {          // audio players ask for byte ranges
  const m = /bytes=(\d+)-(\d*)/.exec(req.headers.get('range') || '');
  if (!m || res.type === 'opaque') return res;
  const data = await res.arrayBuffer(), from = +m[1], to = m[2] ? +m[2] : data.byteLength - 1;
  return new Response(data.slice(from, to + 1), {status: 206, headers: {
    'Content-Type': 'audio/mpeg', 'Content-Range': `bytes ${from}-${to}/${data.byteLength}`}});
}
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET') return;
  const fixed = /^(api\.quran\.com|verses\.quran\.com|fonts\.(googleapis|gstatic)\.com)$/.test(url.hostname);
  if (fixed) {
    e.respondWith(caches.match(req.url).then(async hit => {
      if (hit) return slice(req, hit);
      const res = await fetch(req);
      if (url.hostname.startsWith('fonts.')) (await caches.open(SITE)).put(req.url, res.clone());
      return res;
    }));
  } else if (url.origin === location.origin && !req.headers.has('range')) {
    e.respondWith(fetch(req).then(async res => {
      if (res.ok) (await caches.open(SITE)).put(req.url, res.clone());
      return res;
    }).catch(() => caches.match(req.url, {ignoreSearch: true})));
  }
});
