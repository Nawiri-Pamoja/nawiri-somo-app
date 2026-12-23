/* ================= SEND · SUPER-HELPERS · REVIEW =================
   "Send" puts everything new from this device into contributions/inbox/ on GitHub, through the receiving
   Worker (worker/somo-inbox.js, address in config.json). Nothing from a normal helper reaches children
   before a super-helper of that language said yes (tools/merge_contributions.py).
   Super-helpers have a personal key (tools/make_key.py) for Dholuo, English or both. Their app loads
   review/queue.json when online, shows "🔔 N to check", and sends their answers with the next "Send".
   State here uses var/function only: this file runs after init() in app_views.js. */
var REVQ = null;            // review items for this super-helper, null = not loaded (offline or no key)
var SEND = null;            // the send in progress
S.rev = S.rev || {ans: {}, sent: {}};
S.sentNotes = S.sentNotes || [];   // the last 50 sent notes: {at, text (first 80 characters), lang, id, c, st: done|seen, told} (issue #79)
function langName(l) { return l === 'luo' ? 'Dholuo' : l === 'en' ? 'English' : l === 'admin' ? 'the admin' : 'everyone'; }
function supLangs() { return S.sup ? S.sup.langs.filter(l => l !== 'admin').map(langName).join(' and ') : ''; }
function mb(n) { return n < 1e6 ? Math.max(1, Math.round(n / 1e3)) + ' KB' : (n / 1e6).toFixed(n < 1e7 ? 1 : 0) + ' MB'; }

/* ---------- what this device has that is new ---------- */
async function collect(since) {
  const audio = {}, edits = {}, added = S.added.filter(w => (w.at || 1) > since);
  Object.keys(S.edits).forEach(k => { if ((S.edits[k].at || 1) > since) edits[k] = S.edits[k]; });
  let keys = []; try { keys = await DB.keys(); } catch (e) {}
  for (const k of keys) { const r = await DB.get(k); if (r && r.blob && (r.ts || 1) > since) audio[k] = {mime: r.mime, ts: r.ts, by: r.by || helperBy(), data: await b64(r.blob)}; }
  return {edits, added, audio, notes: (S.notes || []).filter(n => n.at > since)};
}
function contribHead(since) { return {app: 'nawiri-pamoja-contrib', v: 1, at: new Date().toISOString(), by: helperBy(), device: S.dev, consent: true, licence: 'CC BY-SA 4.0', since}; }
function answersSince(since) { return Object.keys(S.rev.ans).filter(c => (S.rev.ans[c].at || 1) > since).map(c => ({c, a: S.rev.ans[c].a, v: S.rev.ans[c].v || '', at: S.rev.ans[c].at})); }   // for a file (#174)
function unsentAnswers() { return Object.keys(S.rev.ans).filter(c => !S.rev.sent[c]).map(c => ({c, a: S.rev.ans[c].a, v: S.rev.ans[c].v || '', at: S.rev.ans[c].at})); }
/* ---------- what became of the helper's notes (issue #79) ----------
   A sent note keeps a short copy here. The build publishes only ids and states (review/queue.json "done":
   {c: done|seen}); c is the change id tools/merge_contributions.py gives the note: sha1(kind|key|device|ts|text)[:12]. */
async function noteC(n) {
  try {
    const dev = String(S.dev || '').trim().slice(0, 24), ts = Math.floor(+n.at || 0), nid = /^[a-z0-9_-]{1,80}$/.test(String(n.id || '')) ? n.id : '';
    const text = Array.from(String(n.text || '').trim()).slice(0, 1000).join('');
    const h = await crypto.subtle.digest('SHA-1', new TextEncoder().encode(['note', (nid || '-') + '|' + dev + '|' + ts, dev, ts, text].join('|')));
    return Array.from(new Uint8Array(h), b => b.toString(16).padStart(2, '0')).join('').slice(0, 12);
  } catch (e) { return ''; }       // no crypto.subtle (not https): the note stays “waiting”
}
async function sentCopies(notes) { const out = []; for (const n of notes || []) out.push({at: n.at, text: String(n.text || '').trim().slice(0, 80), lang: n.lang, id: n.id || '', c: await noteC(n)}); return out; }
function keepSent(copies) {
  S.sentNotes = (S.sentNotes || []).concat(copies.filter(x => !(S.sentNotes || []).some(y => y.at === x.at))).sort((a, b) => a.at - b.at).slice(-50);
}
function dropSent(notes) {            // after a confirmed send (not after a file, #174): only the notes that were in it leave S.notes (at is unique: stamp(), #151)
  const out = new Set((notes || []).map(n => n.at)); S.notes = (S.notes || []).filter(n => !out.has(n.at));
}
function notesWaiting() { return (S.sentNotes || []).some(n => n.c && !n.st); }
function notesDone(done) {            // states from the published queue; a note never goes back to “waiting”
  let ch = false;
  (S.sentNotes || []).forEach(n => { const st = n.c && done && done[n.c]; if ((st === 'done' || st === 'seen') && n.st !== st) { n.st = st; n.told = 0; ch = true; } });
  if (ch) save(); return ch;
}
function notesNews() {                // one toast for what was finished since the helper last looked; true when it showed one (#312: the dot on “More ⋯”)
  const fresh = (S.sentNotes || []).filter(n => n.st && !n.told); if (!fresh.length) return false;
  fresh.forEach(n => n.told = 1); save();
  const d = fresh.filter(n => n.st === 'done').length, s = fresh.length - d;
  toast(d ? `✓ Erokamano! ${d} of your notes ${d === 1 ? 'is' : 'are'} done.${s ? ' ' + s + ' seen.' : ''}` : `👀 Erokamano! ${s} of your notes ${s === 1 ? 'was' : 'were'} seen.`);
  return true;
}
function notesList() {                // under “More ⋯” in the helper area (#312): newest first
  const l = (S.sentNotes || []).slice().reverse(); if (!l.length) return '';
  const row = n => `<li><span>${n.st === 'done' ? '✓ Done, thanks!' : n.st === 'seen' ? '👀 Seen, thanks!' : '⏳ waiting'}</span> <i>${esc(n.text)}</i></li>`;
  return `<div class="mynotes"><b>Your notes</b><ul>${l.slice(0, 5).map(row).join('')}</ul>${l.length > 5 ? `<details><summary>all ${l.length}</summary><ul>${l.slice(5).map(row).join('')}</ul></details>` : ''}</div>`;
}

/* big sends are split into parts of about 6 MB, so a weak connection only has to repeat a small part */
function splitParts(data, dec, since) {
  const parts = [], LIM = 6e6; let cur = {...contribHead(since), edits: data.edits, added: data.added, notes: data.notes || [], audio: {}, decisions: dec}, size = JSON.stringify(cur).length;
  for (const [k, v] of Object.entries(data.audio)) {
    const n = v.data.length + 200;
    if (size + n > LIM && Object.keys(cur.audio).length) { parts.push(cur); cur = {...contribHead(since), edits: {}, added: [], notes: [], audio: {}, decisions: []}; size = 300; }
    cur.audio[k] = v; size += n;
  }
  parts.push(cur);
  return parts.map(p => JSON.stringify(p));
}

/* ---------- the send button ---------- */
function sheet(html, btns) {
  closeModal(); const d = document.createElement('div'); d.id = 'modal'; d.className = 'modal';
  d.innerHTML = `<div class="sheet c sendsh">${html}<div class="sendb">${btns.map(b => `<button class="btn ${b[2] || ''}" onclick="${b[1]}">${b[0]}</button>`).join('')}</div></div>`;
  document.body.appendChild(d);
}
function agreeSheet(then, what) {      // before the first send or file: the agreement (then = what goes on after “Yes, I agree”)
  sheet(`<div class="pic lg">🤝</div><div class="tt">One question first</div><p>Do you agree that your corrections, words and voices are published freely in the Nawiri Pamoja app (licence CC BY-SA 4.0), with your name in the thank-you list?</p>
    <input id="aname" placeholder="Your name or a nickname" maxlength="40" value="${esc(S.helper.name)}">`,
    [['☑ Yes, I agree – ' + what, "S.helper.name=$('aname').value.trim().slice(0,40);S.helper.ok=true;save();closeModal();" + then], ['Not now', 'closeModal()', 'alt']]);
}
async function sendAll(pinned) {
  if (!CONFIG.sendUrl) return exportAll(false);
  if (!S.helper.ok) return agreeSheet('sendAll()', 'send');
  if (!navigator.onLine) return sheet(`<div class="pic lg">📶</div><div class="tt">No internet</div><p>Please connect to the internet first (Wi-Fi is best), then tap “Send” again. Nothing is lost: everything stays on this device until it is sent.</p>`,
    [['OK', 'closeModal()'], ['💾 Save a backup file', 'closeModal();exportAll(false)', 'alt']]);
  if (S.sup && S.sup.pin && !pinned) return sendPin();     // a super-helper's send goes live: the PIN right before, every time (issue #49)
  sheet('<div class="pic lg">⏳</div><p>Getting everything ready …</p>', []);
  const now = stamp(), since = S.lastSend || 0; let data;      // only a confirmed send counts as sent, never a file (#174)
  try { data = await collect(since); } catch (e) { closeModal(); toast('Could not read the recordings'); return; }
  const dec = unsentAnswers(), n = Object.keys(data.edits).length + data.added.length + Object.keys(data.audio).length + data.notes.length + dec.length;
  if (!n) { closeModal(); toast('Nothing new to send ✓'); return; }
  const parts = splitParts(data, dec, since), bytes = parts.reduce((a, p) => a + p.length, 0), kept = await sentCopies(data.notes);
  SEND = {parts, now, dec, n, bytes, kept, notes: data.notes, i: 0};
  const c = navigator.connection, type = c && c.type;
  const pl = (n, w) => n + ' ' + w + (n === 1 ? '' : 's'), ne = Object.keys(data.edits).length, na = Object.keys(data.audio).length;
  const what = `<p class="note">${[ne && pl(ne, 'correction'), data.added.length && pl(data.added.length, 'word'), na && pl(na, 'recording'), data.notes.length && pl(data.notes.length, 'note'), dec.length && pl(dec.length, 'review answer')].filter(Boolean).join(' · ')}</p>`;
  if (type === 'cellular') return sheet(`<div class="pic lg">📱</div><div class="tt">Mobile data</div><p>This is about <b>${mb(bytes)}</b>. Send it now with mobile data, or wait until you have Wi-Fi?</p>${what}`,
    [['📤 Send now', 'doSend()'], ['Wait for Wi-Fi', 'closeModal()', 'alt']]);
  if ((!type || type === 'unknown' || type === 'other') && bytes > 1e6) return sheet(`<div class="pic lg">📤</div><div class="tt">About ${mb(bytes)}</div><p>Are you on Wi-Fi? On mobile data this uses about <b>${mb(bytes)}</b>.</p>${what}`,
    [['📤 Send now', 'doSend()'], ['Later', 'closeModal()', 'alt']]);
  doSend();
}
async function doSend() {
  const s = SEND; if (!s) return;
  for (; s.i < s.parts.length; s.i++) {
    sheet(`<div class="pic lg">📤</div><div class="tt">Sending${s.parts.length > 1 ? ' ' + (s.i + 1) + ' / ' + s.parts.length : ''} …</div><div class="sbar"><i style="width:${Math.round(100 * s.i / s.parts.length)}%"></i></div><p class="note">${mb(s.bytes)} · please keep the app open</p>`, []);
    let r = null, j = {};
    try {
      const ac = new AbortController(), t = setTimeout(() => ac.abort(), 180000);
      r = await fetch(CONFIG.sendUrl + '/send', {method: 'POST', body: s.parts[s.i], signal: ac.signal,
        headers: Object.assign({'Content-Type': 'application/json'}, S.sup ? {'X-Somo-Key': S.sup.key} : {})});
      clearTimeout(t); try { j = await r.json(); } catch (e) {}
    } catch (e) { r = null; }
    if (!r || !r.ok || !j.ok) {
      const why = j && j.error === 'paused' ? 'Sending is paused at the moment.' : !navigator.onLine ? 'The internet connection was lost.' : 'The connection was too weak or the server did not answer.';
      return sheet(`<div class="pic lg">😕</div><div class="tt">Not sent yet</div><p>${why} Nothing is lost – try again later${s.i ? ' (' + s.i + ' of ' + s.parts.length + ' parts already arrived)' : ''}.</p>`,
        [['↻ Try again', 'doSend()'], ['💾 Save a backup file', 'closeModal();exportAll(false)', 'alt'], ['Close', 'closeModal()', 'alt']]);
    }
  }
  s.dec.forEach(d => S.rev.sent[d.c] = 1); S.lastSend = s.now; keepSent(s.kept); dropSent(s.notes); save(); SEND = null;
  const mine = supLangs();
  sheet(`<div class="pic lg">✅</div><div class="tt">Sent. Erokamano!</div><p>${S.sup ? `Your ${mine} work goes into the app with the next update (usually within an hour).${S.sup.langs.length < 2 ? ' Other things are checked by the other super-helper.' : ''}` : 'A super-helper checks it, then it goes into the app for everyone.'}</p>`,
    [['OK', 'closeModal();afterSend()']]);
}
function afterSend() {          // sent: leave the overview – back to the lesson it was opened from, or to the helper area
  if (view === 'outbox') { ctx.ob = null; if (ctx.lesson && ses) go('ses'); else go('helper'); } else render();
}
var SENDN = 0;                                  // the last count of sendCount(): the iPhone hint on the Helpers page (#327)
async function sendCount() {
  if (!$('sendn') && !$('iosm')) return; const since = S.lastSend || 0;
  let n = Object.keys(S.edits).filter(k => (S.edits[k].at || 1) > since).length + S.added.filter(w => (w.at || 1) > since).length + (S.notes || []).filter(x => x.at > since).length + unsentAnswers().length;
  if (!RECS) await recScan(); const na = recsUnsent(); n += na;       // RECS is kept current (keepRec, delAudio, importAny): no second read (#174)
  if ($('sendn')) $('sendn').textContent = n ? '(' + n + ' new)' : '– all sent ✓';
  SENDN = n; const im = $('iosm'); if (im) im.innerHTML = n ? iosHintH() : '';      // unsent work on an iPhone or iPad not on the Home Screen (#327)
  const w = $('keepw'); if (!w) return;            // under the send button (#100); no line without navigator.storage
  w.innerHTML = na && STORE.persisted !== null ? `📤 ${na} recording${na === 1 ? '' : 's'} not sent yet` + (storeLow() ? '<br><b>⚠ Send soon: this phone may delete unsent recordings when it is full.</b>' : '') : '';
}

/* ---------- unsent recordings stay safe on big recording days (#100) ----------
   Unsent recordings live only in IndexedDB. Chrome may clear "best-effort" storage on a nearly full phone, so the app
   asks to keep it (persist(): no prompt, Chrome decides silently). The answer is kept in memory only. */
var STORE = {persisted: null, free: null};     // null = unknown (no navigator.storage)
var RECS = null;                               // recordings on this device: Map key → ts; null = not read yet
async function keepStorage() {                 // the helper area opens, a recording is kept
  const s = navigator.storage; if (!s || !s.persist || !s.persisted) return;
  try { if (STORE.persisted !== true) STORE.persisted = !!(await s.persisted()) || !!(await s.persist()); } catch (e) {}
  try { if (s.estimate) { const e = await s.estimate(); STORE.free = e && e.quota ? e.quota - (e.usage || 0) : null; } } catch (e) {}
}
function storeLow() { return STORE.persisted === false || (STORE.free !== null && STORE.free < 50e6); }
async function recScan() { const m = new Map(); try { for (const k of await DB.keys()) { const r = await DB.get(k); if (r) m.set(k, r.ts || 1); } } catch (e) {} RECS = m; return m; }
function recsUnsent() { const since = S.lastSend || 0; let n = 0; if (RECS) RECS.forEach(ts => { if (ts > since) n++; }); return n; }
function sendNowPill() {                       // in the recorder: from 30 unsent recordings, only online; never blocks recording
  if (!RECS) { recScan().then(() => { if (view === 'recorder' && !$('modal')) render(); }); return ''; }
  const n = recsUnsent(); return CONFIG.sendUrl && navigator.onLine && n >= 30 ? `<button class="chip sendnow" onclick="sendAll()">📤 Send now (${n})</button>` : '';
}

/* ---------- what will be sent: look, listen, take things out, or keep collecting ---------- */
async function outboxLoad() {
  const since = S.lastSend || 0, audio = []; await guestScan();      // the guest box is not counted, only named (#314)
  try { for (const k of await DB.keys()) { const r = await DB.get(k); if (r && r.blob && (r.ts || 1) > since) audio.push({k, ts: r.ts}); } } catch (e) {}
  ctx.ob = {edits: Object.keys(S.edits).filter(k => (S.edits[k].at || 1) > since).sort((a, b) => S.edits[b].at - S.edits[a].at),
    added: S.added.filter(w => (w.at || 1) > since), audio: audio.sort((a, b) => b.ts - a.ts), notes: (S.notes || []).filter(n => n.at > since), dec: unsentAnswers()};
  if (view === 'outbox') render();
}
function obDrop(kind, k) {
  if (!confirm(kind === 'audio' ? DEL_REC : kind === 'edit' ? 'Take back this change? The app shows the old Dholuo again.' : kind === 'dec' ? 'Take back this answer? The item comes back to your list to check.' : 'Take this out?')) return;
  if (kind === 'edit') delete S.edits[k];
  if (kind === 'word') { S.added = S.added.filter(w => w.at + '' !== k); loadAdded(); }
  if (kind === 'note') S.notes = (S.notes || []).filter(n => n.at + '' !== k);
  if (kind === 'dec') delete S.rev.ans[k];
  save(); if (kind === 'audio') { const [id, lang] = k.split('|'); delAudio(id, lang).then(outboxLoad); } else outboxLoad();
}
VIEWS.outbox = app => {
  if (!ctx.ob) { app.innerHTML = '<div class="card"><div class="pic lg">⏳</div></div>'; outboxLoad(); return; }
  const o = ctx.ob, n = o.edits.length + o.added.length + o.audio.length + o.notes.length + o.dec.length, x = (kind, k) => kind === 'dec' ? `<button class="spk sm" onclick="obDrop('dec','${esc(k)}')" aria-label="Take back this answer">↶</button>` : `<button class="spk sm" onclick="obDrop('${kind}','${esc(k)}')" aria-label="Take out">🗑</button>`;
  const row = (pic, main, small, btns) => `<div class="ropt"><span class="pic sm">${emo(pic || '·')}</span><span class="rtx"><b>${main}</b><small>${small}</small></span>${btns}</div>`;
  const sec = (title, rows) => rows.length ? `<h3>${title} (${rows.length})</h3>` + rows.join('') : '';
  const gn = GBOX ? GBOX.size : 0, gw = gn ? `<p class="note gwait">${gn} guest recording${gn === 1 ? ' waits' : 's wait'} for you to listen. ${gn === 1 ? 'It is' : 'They are'} not sent.</p>` : '';
  const live = S.sup && supLangs() ? `<p class="note">⭐ You are a super-helper: your ${supLangs()} work goes into the app directly. Everything else is checked first.</p>` : '<p class="note">A super-helper checks everything before it goes into the app.</p>';
  app.innerHTML = (ctx.lesson && ses ? `<button class="small-link" onclick="go('ses')">‹ Back to the lesson</button>` : `<button class="small-link" onclick="go('helper')">‹ Helpers</button>`) + `<h2>To send</h2>` + gw + (n ? live : '<div class="card"><div class="pic lg">✅</div><p>Nothing new. Everything is sent.</p></div>') +
    sec('✎ Corrections', o.edits.map(k => { const it = I(k), e = S.edits[k]; return row(it && it.pic, esc(e.luo), esc(it ? it.en : k) + (e.status === 'confirmed' ? ' · “this is right”' : '') + (e.note ? ' · “' + esc(e.note) + '”' : ''), x('edit', k)); })) +
    sec('+ New words', o.added.map(w => row(w.pic, esc(w.luo), esc(w.en), x('word', w.at)))) +
    sec('🎙️ Recordings', o.audio.map(a => { const [id, lang] = a.k.split('|'), it = I(id); return row(it && it.pic, esc(it ? sayText(it, lang) : id), langName(lang) + ' · ' + new Date(a.ts).toLocaleDateString(),
      `<button class="spk sm" onclick="playAudio('${id}','${lang}')">▶</button>` + x('audio', a.k)); })) +
    sec('💬 Notes', o.notes.map(t => { const it = t.id && I(t.id); return row(it ? it.pic : '💬', esc(t.text), (it ? esc(it.en) + ' · ' : '') + 'for ' + langName(t.lang), x('note', t.at)); })) +
    sec('🔔 Your review answers', o.dec.map(d => row({ok: '✓', fix: '✎', fwd: '🚩', issue: '🐙'}[d.a] || '✗', {ok: 'right / good / done', fix: esc(d.v), fwd: 'passed on to the admin', issue: 'make a GitHub issue' + (d.v ? ': ' + esc(d.v) : '')}[d.a] || 'wrong / not good / dismissed', '', x('dec', d.c)))) +
    (n ? `<button class="btn wide" onclick="sendAll()">📤 Send ${n === 1 ? 'it' : 'all ' + n}</button><p class="note c">Not sure yet? Just leave it here and send later – nothing is lost.</p>` : '');
};

/* ---------- super-helper key ---------- */
async function setKey(key) {
  key = String(key || '').trim(); if (!key) return;
  if (!CONFIG.sendUrl) { toast('Sending is not set up in this version of the app'); return; }
  if (!navigator.onLine) { S.pendingKey = key; save(); toast('Saved. Connect to the internet, then open the helper area to finish'); return; }
  try {
    const r = await fetch(CONFIG.sendUrl + '/whoami', {headers: {'X-Somo-Key': key}}), j = await r.json();
    if (r.ok && j.ok) { NEWSUP = {key, name: j.name, langs: j.langs}; go('pin', {mode: 'new'}); }      // saved only once a PIN is chosen
    else { delete S.pendingKey; save(); toast('This key is not valid'); }
  } catch (e) { S.pendingKey = key; save(); toast('Could not check the key – open the helper area again with internet'); }
}
/* ---------- PIN: children use super-helpers' devices too ----------
   With a super-helper key on the device, the helper area opens only with a 4-digit PIN (instead of the sum),
   and helper mode closes by itself after 10 minutes without a touch, and whenever the learner changes (go('who')).
   "Send" asks for the PIN again (sendPin), because what a super-helper sends goes live. Forgot the PIN: open the key link again. */
var NEWSUP = null, helperTouch = Date.now();
/* locked after 5 wrong tries: only while the end of the lock is at most 1 minute away (#152). A clock that jumped back
   (empty battery: 2010) would otherwise lock the device for years; such a lock counts as none, the counter starts again. */
function pinLocked() { const r = (S.pinLock || 0) - Date.now(); return r > 0 && r <= 60000; }
function pinHash(p) { let h = 2166136261; const s = 'somo|' + S.dev + '|' + p; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h.toString(36); }
VIEWS.pin = app => {
  const isNew = ctx.mode === 'new', locked = !isNew && pinLocked();
  app.innerHTML = `<div class="card c"><div class="pic lg">🔒</div>
    <div class="tt">${isNew ? (ctx.first ? 'Type the PIN once more' : 'Choose a PIN') : 'Super-helper PIN'}</div>
    <p class="note">${isNew ? `${esc((NEWSUP || S.sup || {}).name || '')}: children use this device too. With a PIN only you can open the helper area. Choose 4 digits you remember.` : locked ? 'Too many tries. Please wait a minute.' : 'Type your 4-digit PIN.'}</p>
    <input id="pin" class="tin pin" type="password" inputmode="numeric" pattern="[0-9]*" maxlength="4" autocomplete="off" ${locked ? 'disabled' : ''} oninput="this.value=this.value.replace(/\D/g,'');if(this.value.length===4)pinTry(this.value)">
    ${isNew ? '' : '<p class="note">Forgot the PIN? Open your super-helper link again.</p>'}</div>
    <button class="small-link" onclick="pinCancel()">‹ Back</button>`;
  setTimeout(() => { try { $('pin').focus(); } catch (e) {} }, 50);
};
function pinTry(v) {
  if (!/^\d{4}$/.test(v)) return;
  if (ctx.mode === 'new') {
    if (!ctx.first) { ctx.first = v; render(); return; }
    if (ctx.first !== v) { ctx.first = null; toast('Not the same – please choose again'); render(); return; }
    const n = NEWSUP || S.sup; if (!n) return go('who');
    S.sup = {key: n.key, name: n.name, langs: n.langs, pin: pinHash(v)}; NEWSUP = null; delete S.pendingKey; S.pinTries = 0;
    if (!S.helper.name) S.helper.name = n.name; save();
    toast('⭐ Super-helper: ' + n.name + ' · ' + n.langs.map(langName).join(' + ')); helper = true; helperTouch = Date.now(); REVQ = null; queueAt = 0; refreshQueue(); go('helper'); return;
  }
  if (pinOk(v)) { helper = true; helperTouch = Date.now(); go('helper'); return; }
  render();
}
function pinOk(v) {           // the typed PIN is right? 5 wrong tries → 1 minute wait
  if (!S.sup || pinLocked()) return false;
  if (pinHash(v) === S.sup.pin) { S.pinTries = 0; save(); return true; }
  S.pinTries = (S.pinTries || 0) + 1; if (S.pinTries >= 5) { S.pinLock = Date.now() + 60000; S.pinTries = 0; }
  save(); toast('✗'); return false;
}
function sendPin() {          // before "Send" on a super-helper's device: a child who finds helper mode still open cannot send
  const locked = pinLocked();
  sheet(`<div class="pic lg">🔒</div><div class="tt">Super-helper PIN</div><p class="note">${locked ? 'Too many tries. Please wait a minute.' : 'Your work goes into the app directly. Type your PIN to send it.'}</p>
    <input id="sendpin" class="tin pin" type="password" inputmode="numeric" maxlength="4" autocomplete="off" ${locked ? 'disabled' : ''} oninput="this.value=this.value.replace(/\D/g,'');if(this.value.length===4)sendPinTry(this.value)">`, [['Not now', 'closeModal()', 'alt']]);
  setTimeout(() => { try { $('sendpin').focus(); } catch (e) {} }, 50);
}
function sendPinTry(v) { if (pinOk(v)) { helperTouch = Date.now(); closeModal(); sendAll(true); } else sendPin(); }
function pinCancel() { NEWSUP = null; adultLeave(); }   // back to where ⚙ was tapped (#72)
['pointerdown', 'keydown'].forEach(e => document.addEventListener(e, () => { helperTouch = Date.now(); }, true));
function helperIdle() { if (helper && S.sup && Date.now() - helperTouch > 600000) { helper = false; QUICK = false; if (view === 'ses' || view === 'duel') return; closeModal(); go(P() ? 'home' : 'who'); } }   // never interrupt a child's lesson
setInterval(helperIdle, 20000);

function dropKey() { if (!confirm('Remove the super-helper key from this device?')) return; delete S.sup; delete S.pinTries; delete S.pinLock; REVQ = null; save(); render(); }

/* ---------- the review queue ---------- */
var REVWARN = {quiet: 'very quiet – listen carefully', short: 'cut off?', long: 'very long', clipped: 'distorted – too loud?', text: 'link or digits in the text'};   // automatic checks (issue #78)
function revWarn(o) { return (o.warn || []).filter(w => REVWARN[w]).map(w => `<small class="rwarn">⚠ ${REVWARN[w]}</small>`).join(''); }
function openItems() { return (REVQ || []).filter(i => !i.opts.every(o => S.rev.ans[o.c])); }
function revBadge() { const n = S.sup && REVQ ? openItems().length : 0; return n ? ` <b class="bell">🔔 ${n}</b>` : ''; }
var queueAt = 0;
async function refreshQueue() {
  const mine = !S.sup && view === 'helper' && notesWaiting();      // a normal helper: only in the helper area, only with notes still waiting
  if (!(S.sup || mine) || !navigator.onLine || !/^https?:/.test(location.protocol) || Date.now() - queueAt < 30000) return;   // at most every 30 s
  queueAt = Date.now();
  try {
    const r = await fetch(CONFIG.queueUrl + '?t=' + Date.now(), {cache: 'no-store'}); if (!r.ok) return;
    const q = await r.json(), all = q.items || [], inq = new Set([].concat(...all.map(i => i.opts.map(o => o.c))));
    const news = notesDone(q.done), typing = document.activeElement && /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
    if (!S.sup) { if (news && view === 'helper' && !$('modal') && !typing) render(); return; }
    Object.keys(S.rev.ans).forEach(c => { if (!inq.has(c) && S.rev.sent[c]) { delete S.rev.ans[c]; delete S.rev.sent[c]; } });   // decided and published
    const first = REVQ === null;
    REVQ = all.filter(i => S.sup.langs.includes(i.lang) || i.lang === 'any'); save();
    if (!$('modal') && !typing && (['who', 'helper'].includes(view) || (view === 'rev' && first))) render();   // never wipe what someone is typing
  } catch (e) {}
}
function playUrl(u) { return new Promise(res => { try { if (curAudio) curAudio.pause(); const a = new Audio(u); curAudio = a; a.onended = a.onerror = () => res(true); a.play().catch(() => res(false)); } catch (e) { res(false); } }); }
function revAnswer(kind, arg) {
  const item = (REVQ || []).find(i => i.q === ctx.q && i.lang === ctx.ql); if (!item) return; const at = stamp();
  item.opts.forEach(o => S.rev.ans[o.c] = {a: 'no', at});
  if (kind === 'pick') S.rev.ans[arg] = {a: 'ok', at};
  if (kind === 'fix') { const v = apos(String(arg || '').trim()).slice(0, 300); if (!v) return; S.rev.ans[item.opts[item.opts.length - 1].c] = {a: 'fix', v, at}; }
  if (kind === 'fwd') item.opts.forEach(o => S.rev.ans[o.c] = {a: 'fwd', at});   // 🚩 Not OK: every suggestion of the item goes to the admin (#148)
  if (kind === 'issue') { const v = String(arg || '').trim().slice(0, 1000);    // a passed-on edit, word or recording: every suggestion (#166)
    (item.kind === 'note' ? item.opts.slice(0, 1) : item.opts).forEach(o => S.rev.ans[o.c] = {a: 'issue', v, at}); }
  if (kind === 'none' && item.kind === 'audio' && item.lang !== 'admin') revDropOwn(item);   // #176: her own rejected clip leaves the device
  save(); if (SAVEFAIL) savedToast();      // #154: an answer that could not be stored says so
  else if (kind === 'fwd' || kind === 'issue') toast(kind === 'fwd' ? '🚩 Goes to the admin with your next “Send”' : '🐙 Becomes an issue with your next “Send”');
  ctx.fix = false; ctx.iss = false; ctx.open = null; stopSound(); render();
}
/* A super-helper's own flagged recording (#78) comes back in her list (#176). An option is this device's own recording when
   the recording stored here for that entry and language has the same time stamp (names do not help: senders show as
   roles, #149). Then the row says “Your recording”, “↻ Record again” opens the entry's sheet, and “✗ Not good” also removes
   the rejected clip from the device, so the plan counts the entry as open again. A newer take (another stamp) stays. */
function revKey(it) { return it.id + '|' + (it.q.split('|')[1] || it.lang); }
function revOwn(it, o) { return it.kind === 'audio' && it.lang !== 'admin' && !!RECS && RECS.get(revKey(it)) === o.at; }
function revDropOwn(item) { const k = revKey(item), j = k.lastIndexOf('|');
  (RECS ? Promise.resolve(RECS) : recScan()).then(m => { if (item.opts.some(o => m.get(k) === o.at)) delAudio(k.slice(0, j), k.slice(j + 1)); }); }
var REDO = null;              // “↻ Record again”: the list item whose own clip is being replaced (cleared when the sheet closes)
function revRedo() { const item = (REVQ || []).find(i => i.q === ctx.q && i.lang === ctx.ql); if (!item) return; stopSound(); openEdit(item.id); REDO = {q: item.q, ql: item.lang}; }
function revRedone(key) {     // keepRec(): a new recording of that entry was kept → the old one is answered “not good”, the item leaves the list
  const r = REDO, item = r && (REVQ || []).find(i => i.q === r.q && i.lang === r.ql); if (!item || revKey(item) !== key) return;
  REDO = null; const at = stamp(); item.opts.forEach(o => S.rev.ans[o.c] = {a: 'no', at}); save(); if (view === 'rev') render();
}
function revUndo() { const last = Object.keys(S.rev.ans).filter(c => !S.rev.sent[c]).sort((a, b) => S.rev.ans[b].at - S.rev.ans[a].at)[0]; if (!last) return;
  const at = S.rev.ans[last].at; Object.keys(S.rev.ans).forEach(c => { if (S.rev.ans[c].at === at && !S.rev.sent[c]) delete S.rev.ans[c]; }); save(); render(); }
var revScan = null;
VIEWS.rev = app => {
  if (!S.sup) return go('helper');
  const items = openItems().filter(i => !(ctx.skip || []).includes(i.q)), it = items[0], unsent = unsentAnswers().length;
  const back = `<div class="revtop"><button class="small-link" onclick="go('helper')">‹ Helpers</button>${unsent ? `<button class="small-link" onclick="revUndo()">↶ undo</button>` : ''}</div>`;
  if (REVQ === null) { app.innerHTML = back + `<div class="card"><div class="pic lg">📶</div><p>Connect to the internet to see what others sent.</p></div>`; return; }
  if (!it) { app.innerHTML = back + `<div class="card"><div class="pic lg">🎉</div><div class="tt">All checked. Erokamano!</div>
      ${unsent ? `<p>${unsent} answers are ready. Send them now, so the good things go into the app.</p><button class="btn wide" onclick="sendAll()">📤 Send my answers</button>` : '<p class="note">New things appear here when helpers send them.</p>'}</div>`; return; }
  ctx.q = it.q; ctx.ql = it.lang;
  const base = it.id ? I(it.id) : null, o0 = it.opts[0], many = it.opts.length > 1, when = t => t ? new Date(t).toLocaleDateString() : '';
  const pic = emo((base && base.pic) || o0.pic || '⭐', base), en = esc((base && base.en) || o0.en || it.id);
  // Issue #148: nothing plays by itself here (▶ only), notes are folded, and 🚩 passes any item on to the admin.
  // A forwarded edit, word or recording in the admin's list (gone) can only be removed, or removed as a GitHub issue (#166):
  // only a super-helper of its language makes it live.
  const adm = it.lang === 'admin', gone = adm && it.kind !== 'note';
  const later = `<button class="btn alt" onclick="ctx.skip=(ctx.skip||[]).concat(ctx.q);ctx.iss=false;render()">Later ›</button>`;
  const flag = adm ? '' : `<button class="btn alt" onclick="revAnswer('fwd')">🚩 Not OK – to the admin</button>`;
  const issCard = adm && ctx.iss ? `<div class="card"><label class="note">Your comment for the issue (optional, e.g. a translation):</label><textarea id="riss" rows="3"></textarea><button id="rissgo" class="btn wide" onclick="revAnswer('issue',$('riss').value)">🐙 Make the issue</button></div>` : '';
  const btns = gone ? `${issCard}<div class="row3"><button class="btn warn" onclick="revAnswer('none')">✗ Remove</button>${ctx.iss ? '' : `<button class="btn alt" onclick="ctx.iss=true;render()">🐙 Make an issue</button>`}${later}</div>` : '';
  let body = '';
  if (it.kind === 'note') {
    const lesson = o0.unit && PATH.find(u => u.id === o0.unit), open = ctx.open === it.q;
    body = `<p class="note">${adm ? (o0.fwd ? 'Passed on to you by ' + esc(o0.fwd) + '.' : 'Feedback for the admin.') + ' Make a GitHub issue of it, or mark it done.' : (open && lesson ? 'In the lesson “' + esc(lesson.en) + '”. ' : '') + 'Do what is needed, then tap “Done”. Not about ' + langName(it.lang) + ', or not OK? 🚩 to the admin.'}</p>
      ${base ? `<div class="card"><div class="pic lg">${pic}</div><div class="tt">${en}</div><div class="nt">${esc(luoOf(base))}</div>${hasAudio(base.id, 'en') || hasAudio(base.id, 'luo') ? `<button class="chip" onclick="playAudio('${base.id}','luo')">▶ Dholuo</button> <button class="chip" onclick="playAudio('${base.id}','en')">▶ English</button>` : ''}</div>` : ''}
      ${open ? it.opts.map(o => `<div class="ropt"><span class="rtx"><b>💬 ${esc(o.text)}</b><small>${esc(o.by || '?')} · ${when(o.at)}${o.ctx ? ' · ' + esc(o.ctx) : ''}</small></span></div>`).join('') : `<button class="ropt fbit rfold" onclick="ctx.open=ctx.q;render()"><span class="rtx">💬 A note from a helper – tap to read</span></button>`}
      ${issCard}
      <div class="row3">${adm ? (ctx.iss ? '' : `<button class="btn" onclick="ctx.iss=true;render()">🐙 Make an issue</button>`) : base ? `<button class="btn alt" onclick="openEdit('${base.id}')">✎ Fix it now</button>` : ''}<button class="btn ${adm ? 'alt' : ''}" onclick="revAnswer('pick','${o0.c}')">✓ Done</button><button class="btn warn" onclick="revAnswer('none')">✗ Dismiss</button>${flag}${later}</div>`;
  } else if (it.kind === 'audio') {
    const al = it.q.split('|')[1] || it.lang, text = base ? (al === 'en' ? base.en : luoOf(base)) : it.id;   // the recording's language (also in the admin's list)
    if (!RECS && !adm) revScan = revScan || recScan().then(() => { revScan = null; if (view === 'rev') render(); });   // which clip is this device's own (#176)
    const own = it.opts.map(o => revOwn(it, o));
    body = `<p class="note">${gone ? 'Passed on as not OK.' : many ? 'Several recordings – which one sounds right and clear?' : own[0] ? 'Your own recording was marked. Listen: keep it (✓ Good) or record it again.' : 'Is this recording right and clear?'}</p>
      <div class="card"><div class="pic lg">${pic}</div><div class="tt">${esc(text)}</div>${it.now ? `<button class="chip" onclick="playAudio('${it.id}','${al}')">▶ the one in the app now</button>` : ''}</div>
      ${it.opts.map((o, n) => `<div class="ropt${own[n] ? ' own' : ''}"><button class="bigspk sm" onclick="playUrl('${o.url}')">▶</button><span class="rby">${many ? '<b>' + 'ABCDEFGH'[n] + '</b> · ' : ''}${own[n] ? 'Your recording' : esc(o.by || '?')} · ${when(o.at)}${revWarn(o)}</span>
        ${gone ? '' : `<span class="rown"><button class="btn" onclick="revAnswer('pick','${o.c}')">✓ ${many ? 'This one' : 'Good'}</button>${own[n] ? `<button class="btn alt" onclick="revRedo()">↻ Record again</button>` : ''}</span>`}</div>`).join('')}
      ${btns || `<div class="row3"><button class="btn warn" onclick="revAnswer('none')">✗ ${many ? 'None of them' : 'Not good'}</button>${flag}${later}</div>`}`;
  } else {
    const now = it.kind === 'edit' ? (it.now || (base ? luoOf(base) : '')) : '';
    body = `<p class="note">${gone ? 'Passed on as not OK.' : it.kind === 'word' ? 'A new word for the app. Is the Dholuo right?' : many ? 'Helpers suggest different Dholuo. Which one is right?' : o0.luo === now ? 'A helper says this Dholuo is right. Is it?' : 'A helper suggests a change. Is it right?'}</p>
      <div class="card"><div class="pic lg">${pic}</div><div class="tt">${en}</div>${now ? `<p class="note">In the app now: <b class="luo">${esc(now)}</b></p>` : ''}</div>
      ${it.opts.map(o => `<div class="ropt"><span class="rtx"><b class="luo">${esc(o.luo)}</b><small>${esc(o.by || '?')} · ${when(o.at)}${o.note ? ' · “' + esc(o.note) + '”' : ''}</small>${revWarn(o)}</span>
        ${gone ? '' : `<button class="btn" onclick="revAnswer('pick','${o.c}')">✓ ${many ? 'This one' : 'Right'}</button>`}</div>`).join('')}
      ${ctx.fix && !gone ? `<div class="card"><label class="note">Correct is:</label><input id="rfix" value="${esc(it.opts[it.opts.length - 1].luo)}" onkeydown="if(event.key==='Enter')revAnswer('fix',this.value)"><button class="btn wide" onclick="revAnswer('fix',$('rfix').value)">✓ Save</button></div>` : ''}
      ${btns || `<div class="row3"><button class="btn warn" onclick="revAnswer('none')">✗ ${many ? 'None' : 'Wrong'}</button><button class="btn alt" onclick="ctx.fix=true;render();setTimeout(()=>{try{$('rfix').focus()}catch(e){}},50)">✎ Correct is …</button>${flag}${later}</div>`}`;
  }
  app.innerHTML = back + `<p class="note c">${adm ? 'Admin' : langName(it.lang)} · ${items.length} to check</p>` + body;
};

/* ---------- start ---------- */
(function sendInit() {
  const m = /[#&]superkey=([A-Za-z0-9_-]{16,100})/.exec(location.hash || '');
  if (m) { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {} setKey(m[1]); }   // then: choose a PIN
  setTimeout(refreshQueue, 1200);
  window.addEventListener('online', refreshQueue);
  ['online', 'offline'].forEach(e => window.addEventListener(e, () => { if (view === 'recorder' && !$('modal')) render(); }));   // the 📤 Send now pill (#100)
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') refreshQueue(); });   // back to the app      // a key saved offline is checked when someone opens the helper area
})();
