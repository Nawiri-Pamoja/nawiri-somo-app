/* Nawiri Pamoja service worker: makes the app work offline.
   VERSION and AUDIO are set automatically by the deploy workflow
   (.github/workflows/deploy.yml). Edit them by hand only when uploading manually:
   - VERSION: change whenever index.html (or other app files) change
   - AUDIO:   change whenever recordings in audio/ change */
const VERSION = 'np-v2';
const AUDIO = 'np-audio-v1';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'audio/manifest.json'];
const isVoice = url => /\/audio\/(luo|en)\//.test(url.pathname);
const isPic = url => /\/pics\/(noto|own)\//.test(url.pathname);   // learning pictures as files (#59)

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const app = await caches.open(VERSION);
    await app.addAll(SHELL);
    // Download all hosted voice files and pictures now, so they work offline. Only new or changed files
    // are fetched; a failed file never blocks the installation.
    const ac = await caches.open(AUDIO);
    const keep = async urls => {
      for (let i = 0; i < urls.length; i += 8) {
        // unchanged files (same fingerprint) are copied from the previous cache instead of downloaded again
        await Promise.all(urls.slice(i, i + 8).map(async u => { try { if (await ac.match(u)) return; const old = await caches.match(u); if (old) await ac.put(u, old); else await ac.add(u); } catch (err) {} }));
      }
    };
    try {
      const m = await (await fetch('audio/manifest.json', {cache: 'no-store'})).json();
      const urls = [];
      for (const l of ['luo', 'en']) for (const [id, val] of Object.entries(m[l] || {})) { const [ext, v] = String(val).split(':'); urls.push('audio/' + l + '/' + id + '.' + ext + (v ? '?v=' + v : '')); }
      await keep(urls);
    } catch (err) {}
    // the learning pictures (pics/manifest.json, written by build.py: every file with ?v=fingerprint) go into the same media cache
    try { await keep((await (await fetch('pics/manifest.json', {cache: 'no-store'})).json()).filter(u => typeof u === 'string' && /^pics\//.test(u))); } catch (err) {}
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== AUDIO).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (/\/review\//.test(url.pathname)) return;      // the review queue for super-helpers: always fresh from the network
  const store = (name, res) => { if (res && res.ok) { const copy = res.clone(); caches.open(name).then(c => c.put(req, copy)); } return res; };
  // voice files and pictures: cache first (they rarely change; a new version has a new ?v=)
  if (isVoice(url) || isPic(url)) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => store(AUDIO, res))));
    return;
  }
  // everything else: show the cached copy immediately, refresh it in the background
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => {
      const net = fetch(req).then(res => store(VERSION, res)).catch(() => hit);
      return hit || net;
    })
  );
});
