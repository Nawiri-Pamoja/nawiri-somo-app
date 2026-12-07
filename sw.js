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
const isMedia = k => /^np-audio-/.test(k);                           // media caches (AUDIO of this and older versions)

/* install: only the app shell (#150). Pictures and voices are filled afterwards, in short steps the page asks for
   (message {fill: true}, see fill()), so a slow connection never makes the install run into Chrome's time limit. */
self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const app = await caches.open(VERSION);
    await app.addAll(SHELL);
    try { await app.add('pics/manifest.json'); } catch (err) {}      // the list of pictures, so the page can count offline
    await self.skipWaiting();
  })());
});

/* activate: old app caches go; old media caches stay until the current AUDIO cache has every file (fill() deletes them),
   so an update on a nearly full device never leaves it without pictures and voices (#150) */
self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && !isMedia(k)).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* the media list: every hosted recording (audio/manifest.json, ?v= fingerprint) and every picture (pics/manifest.json).
   From the network when online (the copy is kept), otherwise the copy in the app cache. */
async function json(u, signal) {
  try {
    const r = await fetch(u, {cache: 'no-store', signal});
    if (r.ok) { const copy = r.clone(); try { await (await caches.open(VERSION)).put(u, copy); } catch (err) {} return await r.json(); }
  } catch (err) {}
  try { const hit = await caches.match(u, {ignoreSearch: true}); return hit ? await hit.json() : null; } catch (err) { return null; }
}
async function mediaList(signal) {
  const voices = [], pics = [];
  const m = await json('audio/manifest.json', signal);
  if (m) for (const l of ['luo', 'en']) for (const [id, val] of Object.entries(m[l] || {})) { const [ext, v] = String(val).split(':'); voices.push('audio/' + l + '/' + id + '.' + ext + (v ? '?v=' + v : '')); }
  const p = await json('pics/manifest.json', signal);
  if (Array.isArray(p)) for (const u of p) if (typeof u === 'string' && /^pics\//.test(u)) pics.push(u);
  return {voices, pics, ok: !!m && Array.isArray(p)};                // ok: both lists known (else never "complete")
}

/* fill the media cache: at most `ms` per call, in batches of 8, skipping what is there; an unchanged file (same ?v=) is
   copied from an older media cache, never downloaded twice. A network error stops (the page asks again later), a full
   storage stops and deletes nothing ({full: true}). When the cache is complete, the older media caches are deleted.
   Progress goes to every open page: {fill: {done, total, pics: [done, total], voices: [done, total], full, more, end}}. */
const FILL_MS = 60000;
let filling = null, now = null;                                      // the running fill and its last state
async function fill(ms) {
  const end = Date.now() + ms, abort = new AbortController(), timer = setTimeout(() => abort.abort(), ms + 20000);
  const {voices, pics, ok} = await mediaList(abort.signal);
  const ac = await caches.open(AUDIO), have = new Set((await ac.keys()).map(r => r.url));
  const abs = u => new URL(u, self.location.href).href;
  const missing = list => list.filter(u => !have.has(abs(u)));
  let mv = missing(voices), mp = missing(pics), full = false, stop = false, last = 0;
  const total = voices.length + pics.length, got = new Set();
  const state = (more, fin) => { const dv = voices.length - mv.filter(u => !got.has(u)).length, dp = pics.length - mp.filter(u => !got.has(u)).length;
    return {done: dv + dp, total, pics: [dp, pics.length], voices: [dv, voices.length], ok, full, more: !!more, end: !!fin}; };
  const tell = async s => { now = s; try { (await self.clients.matchAll({type: 'window'})).forEach(c => c.postMessage({fill: s})); } catch (err) {} };
  const todo = mp.concat(mv);                                        // pictures first: every lesson shows them
  tell(state(todo.length > 0, false));                               // the count at once, also offline
  for (let i = 0; i < todo.length && !full && !stop && Date.now() < end; i += 8) {
    await Promise.all(todo.slice(i, i + 8).map(async u => {
      try {
        const old = await caches.match(u);                           // unchanged: in an older media cache
        if (old) { await ac.put(u, old); got.add(u); return; }
        const r = await fetch(u, {signal: abort.signal});
        if (!r.ok) return;                                           // missing on the server: not counted, tried again later
        await ac.put(u, r); got.add(u);
      } catch (err) { if (err && err.name === 'QuotaExceededError') full = true; else stop = true; }
    }));
    if (Date.now() - last > 1000) { last = Date.now(); tell(state(true, false)); }
  }
  clearTimeout(timer);
  const s = state(false, true); s.more = !full && !stop && s.done < s.total;   // stopped only by the time limit: ask again soon
  if (ok && s.done >= s.total) {                                     // complete: now the older media caches may go
    try { await Promise.all((await caches.keys()).filter(k => isMedia(k) && k !== AUDIO).map(k => caches.delete(k))); } catch (err) {}
  }
  await tell(s);
  return s;
}
self.addEventListener('message', e => {
  if (!e.data || !e.data.fill) return;
  if (!filling) filling = fill(FILL_MS).catch(() => null).then(s => { filling = null; now = null; return s; });
  else if (now && e.source) e.source.postMessage({fill: now});      // a second page (or a reload) learns the count at once
  e.waitUntil(filling);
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
