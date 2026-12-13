/* ================= CORE: helpers, content index, storage, audio, path ================= */
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 44);
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const wait = ms => new Promise(r => setTimeout(r, ms));
function art(n) { return (/^[aeiou]/i.test(n) ? 'an ' : 'a ') + n; }
function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
const dayN = () => { const d = new Date(); return Math.floor((d.getTime() - d.getTimezoneOffset() * 6e4) / 864e5); };

/* ---------- skin tone: people and hands are shown with the darkest skin tone (no switch since #66; our own icons will replace these emoji, #58/#59) ---------- */
const MOD_BASE = /[\u261D\u26F9\u270A-\u270D\u{1F385}\u{1F3C2}-\u{1F3C4}\u{1F3C7}\u{1F3CA}-\u{1F3CC}\u{1F442}\u{1F443}\u{1F446}-\u{1F450}\u{1F466}-\u{1F469}\u{1F46B}-\u{1F46E}\u{1F470}-\u{1F478}\u{1F47C}\u{1F481}-\u{1F483}\u{1F485}-\u{1F487}\u{1F48F}\u{1F491}\u{1F4AA}\u{1F574}\u{1F575}\u{1F57A}\u{1F590}\u{1F595}\u{1F596}\u{1F645}-\u{1F647}\u{1F64B}-\u{1F64F}\u{1F6A3}\u{1F6B4}-\u{1F6B6}\u{1F6C0}\u{1F6CC}\u{1F90C}\u{1F90F}\u{1F918}-\u{1F91C}\u{1F91E}\u{1F91F}\u{1F926}\u{1F930}-\u{1F939}\u{1F93D}\u{1F93E}\u{1F977}\u{1F9B5}\u{1F9B6}\u{1F9B8}\u{1F9B9}\u{1F9BB}\u{1F9CD}-\u{1F9CF}\u{1F9D1}-\u{1F9DD}\u{1FAC3}-\u{1FAC5}\u{1FAF0}-\u{1FAF8}]/u;
function tone(str) {
  if (!str) return str;
  const cps = [...str], runs = []; let run = [];
  cps.forEach((c, i) => { run.push(i); if (c !== '\u200D' && cps[i + 1] !== '\u200D' && !(cps[i + 1] || '').match(/[\uFE0F\u{1F3FB}-\u{1F3FF}\u2640\u2642]/u)) { runs.push(run); run = []; } });
  if (run.length) runs.push(run);
  let out = '';
  runs.forEach(r => { const bases = r.filter(i => MOD_BASE.test(cps[i])).length;
    r.forEach((i, k) => { const c = cps[i]; if (c === '\uFE0F' && k > 0 && MOD_BASE.test(cps[r[k - 1]]) && bases <= 2) return; out += c;
      if (bases <= 2 && MOD_BASE.test(c) && !/[\u{1F3FB}-\u{1F3FF}]/u.test(cps[i + 1] || '')) out += '\u{1F3FF}'; }); });
  return out;
}

/* ---------- learning pictures as files (issue #59): the same picture on every device, also old Android ----------
   build.py injects PICS (picture without FE0F → fingerprint of pics/noto/<code points>.svg) and OWN (item id →
   fingerprint of pics/own/<item id>.svg, the illustrator's picture). emo(str, it) turns a picture into HTML: the item's
   own picture first, else every picture with a Noto file becomes an <img class="emo"> (several for 👁️👁️ or 🐄🐄),
   anything else stays text (digits, ½, letters). A file that cannot load turns back into the emoji text (emoErr), so
   there is never a broken image. Only learning pictures (items, profile animals); not the control icons (#58). */
const SEG = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter('en', {granularity: 'grapheme'}) : null;
const picCode = g => [...g].filter(c => c !== '️').map(c => c.codePointAt(0).toString(16)).join('_');
const emoImg = (src, e, alt) => `<img class="emo" src="${src}" alt="${esc(alt)}" data-e="${esc(e)}" draggable="false" onerror="emoErr(this)">`;
function emoErr(img) { img.replaceWith(img.dataset.e || ''); }
function emo(str, it) {
  str = String(str == null ? '' : str); const alt = (it && it.en) || '';
  const own = it && [it, it.noun && ITEMS[it.noun]].find(x => x && OWN[x.id] && x.pic === str);   // built sentences show their noun's picture
  if (own) return emoImg('pics/own/' + own.id + '.svg?v=' + OWN[own.id], str, alt);
  if (!SEG) return esc(str);                // very old browser: the emoji text, as before
  let out = '', n = 0;
  for (const {segment: g} of SEG.segment(str)) { const v = PICS[g.replace(/️/g, '')];
    out += v ? emoImg('pics/noto/' + picCode(g) + '.svg?v=' + v, g, n++ ? '' : alt) : esc(g); }
  return out;
}

/* ---------- control icons (issue #58, step 4) ----------
   build.py injects UI (name → inline SVG of design/icons/ui/<name>.svg, tools/ui_icons.py). icon('settings', '⚙️')
   shows that icon, or the emoji as before while the design system has not delivered it (an emoji without an icon
   stays). Names: design/icons/ui-list.md. The SVG colours with currentColor follow the control's colour. */
const icon = (name, e) => UI[name] ? `<span class="ico" role="img" aria-label="${esc(e)}">${UI[name]}</span>` : e;

STAGES.forEach(st => st.e = tone(st.e));
/* ---------- content index ---------- */
const ITEMS = {}, TOPICS = {}, KIND = {w: [], p: [], s: [], syl: [], abc: []};
function addItem(o) {
  if (ITEMS[o.id]) o.id += '-2';
  o.pic = tone(o.pic || '💬'); o.picOk = !!o.picOk; o.luo = o.luo || ''; ITEMS[o.id] = o; (KIND[o.kind] || (KIND[o.kind] = [])).push(o); return o;
}
function unsure(s, sentence) {            // returns [text, sure]
  s = (s || '').trim();
  if (sentence) return /[.!?]\?$/.test(s) ? [s.slice(0, -1), false] : [s, true];
  return /\?$/.test(s) ? [s.slice(0, -1), false] : [s, true];
}
function loadBlocks(blocks, kind) {
  blocks.forEach(b => {
    const lines = b.split('\n'), h = lines[0].split('|'), t = TOPICS[h[0]] = {code: h[0], e: tone(h[1]), en: h[2], luo: h[3], kind, ids: []};
    lines.slice(1).forEach(l => {
      const f = l.split('|'); let pic, en, luo;
      if (kind === 'w') { pic = f[0]; en = f[1]; luo = f[2]; } else { pic = '~' + t.e; en = f[0]; luo = f[1]; }
      const [lt, sure] = unsure(luo, kind !== 'w'), ok = pic[0] !== '~';
      const x = kind === 'w' ? f.slice(3) : [], keep = (x.find(v => v[0] === '#') || '').slice(1);     // "…|#old_id": the English word changed, the id must not
      const it = addItem({id: keep || t.code + '_' + slug(en), kind, topic: t.code, pic: ok ? pic : pic.slice(1), picOk: ok, en, luo: lt, sure});
      if (x.includes('kid')) it.kid = true;          // "…|kid": every small child names this picture this way (issue #25, kidPic)
      if (x.includes('nokid')) it.nokid = true;      // "…|nokid": children name this picture differently (issue #117, kidPic)
      t.ids.push(it.id);
    });
  });
}
loadBlocks(WORD_BLOCKS, 'w'); loadBlocks(PHRASE_BLOCKS, 'p'); loadBlocks(SENT_BLOCKS, 's');
const PL = PLURALS.split('\n').map(l => { const f = l.split('|'), ok = f[0][0] !== '~', p = ok ? f[0] : f[0].slice(1), [lt, sure] = unsure(f[4]);
  return addItem({id: 'pl_' + slug(f[2]) + (f[1] === f[2] ? '-many' : ''), kind: 'w', topic: 'pl', pic: p + p, picOk: ok, en: f[1] === f[2] ? 'many ' + f[2] : f[2], luo: lt, sure}).id; });
TOPICS.pl = {code: 'pl', e: '👥', en: 'One and many', luo: 'Achiel gi mang\'eny', kind: 'w', ids: PL};
const BOOKS = BOOK_BLOCKS.map(b => { const L = b.split('\n'), h = L[0].split('|'), bk = {id: h[0], e: h[1], luo: h[2], en: h[3], ids: []};
  L.slice(1).forEach((l, i) => { const f = l.split('|'), [lt, sure] = unsure(f[0], true);
    bk.ids.push(addItem({id: 'bk_' + bk.id + '_' + i, kind: 's', topic: 'bk_' + bk.id, pic: f[2], picOk: true, en: f[1], luo: lt, sure}).id); });
  TOPICS['bk_' + bk.id] = {code: 'bk_' + bk.id, e: bk.e, en: bk.en, luo: bk.luo, kind: 'bk', ids: bk.ids}; return bk; });
DIALOGS.forEach(d => { d.ids = d.lines.split('\n').map((l, i) => { const f = l.split('|'), [lt, sure] = unsure(f[2], true);
  return addItem({id: d.id + '_' + i, kind: 's', topic: d.id, pic: d.e, en: f[1], luo: lt, sure, who: f[0]}).id; }); });
STORIES.forEach(st => { st.ids = []; st.qs = []; st.text.split('\n').forEach((l, i) => { const f = l.split('|');
  if (l[0] === '?') st.qs.push({q: f[0].slice(1), a: f[1], opts: f.slice(1)});
  else { const [lt, sure] = unsure(f[1], true); st.ids.push(addItem({id: st.id + '_' + i, kind: 's', topic: st.id, pic: st.e, en: f[0], luo: lt, sure}).id); } }); });
/* spoken instructions (issue #135, data_ins.js): one item per line, English only until the Dholuo super-helper writes the Dholuo */
INS_LINES.split('\n').forEach(l => { const f = l.split('|'); addItem({id: 'ins_' + f[0], kind: 'ins', topic: 'ins', pic: f[1], picOk: false, en: f[2], luo: unsure(f[3], true)[0], sure: unsure(f[3], true)[1]}); });
/* corrections from native speakers, merged into the build by tools/merge_contributions.py (src/data_community.js) */
Object.keys(COMMUNITY.edits || {}).forEach(id => { const it = ITEMS[id], e = COMMUNITY.edits[id]; if (!it || !e || !e.luo) return;
  it.luo = e.luo; it.sure = true; it.chk = e.status === 'corrected' ? 'corrected' : 'confirmed'; it.note = e.note || ''; });
LIT_SEQ.forEach(l => addItem({id: 'lt_' + slug(l.replace("'", 'x')), kind: 'lt', topic: 'lt', pic: l, en: '', luo: l, sure: true}));
const ltId = l => 'lt_' + slug(l.replace("'", 'x'));
VOWELS.forEach(v => addItem({id: 'syl_' + v, kind: 'syl', topic: 'syl', pic: v, en: '', luo: v, sure: true}));
LIT_SEQ.filter(c => !VOWELS.includes(c)).forEach(c => VOWELS.forEach(v => addItem({id: 'syl_' + slug(c + v), kind: 'syl', topic: 'syl', pic: c + v, en: '', luo: c + v, sure: true})));
ABC.forEach(a => addItem({id: 'abc_' + a[0], kind: 'abc', topic: 'abc', pic: a[1], picOk: true, en: a[2], luo: '', sure: true, letter: a[0]}));
const TRICKY_IDS = TRICKY.map(a => addItem({id: 'tr_' + slug(a[1]), kind: 'w', topic: 'tr', pic: a[0], picOk: true, en: a[1], luo: '', sure: true}).id);
const byEn = {}; KIND.w.forEach(it => { if (!byEn[it.en]) byEn[it.en] = it; });
CVC.forEach((g, k) => { g.ids = g.words.split('|').map(x => { const [pic, w] = x.split(' '), o = byEn[w] || byEn['to ' + w] || {};
  return addItem({id: 'cvc_' + w, kind: 'w', topic: 'cvc', pic, picOk: true, en: w, luo: o.luo || '', sure: o.sure !== false, ref: o.id}).id; }); });
TOPICS.cvc = {code: 'cvc', e: '🔤', en: 'Short English words', luo: 'Weche matindo mag Kisungu', kind: 'w', ids: [].concat(...CVC.map(g => g.ids))};
SIGHT.forEach(g => { g.ids = g.words.split('|').map(x => { const [w, l] = x.split(':');
  return addItem({id: 'sw_' + slug(w) + (w === 'I' ? '-me' : ''), kind: 'sw', topic: 'sw', pic: '👁️', en: w, luo: l || '', sure: true}).id; }); });
const I = id => ITEMS[id];
/* look-alike pictures (issue #116, PIC_LOOKALIKE in data_words.js): two items of one group never share a task.
   lookAlike(x, y): same group; apart(its, n): the first n items of its, leaving out look-alikes of those taken before. */
const LOOK = {}; PIC_LOOKALIKE.trim().split('\n').forEach((l, g) => l.trim().split(/\s+/).forEach(id => { LOOK[id] = g + 1; }));
const lookAlike = (x, y) => !!x && !!y && !!LOOK[x.id] && LOOK[x.id] === LOOK[y.id];
const apart = (its, n) => its.reduce((o, x) => o.length < (n || Infinity) && !o.some(y => lookAlike(x, y)) ? o.concat([x]) : o, []);
/* Everything the app says gets a fixed entry, so helpers can record it (kind 'g' = built sentence, letter, name, question) */
const GEN = {};
PATTERNS.forEach(p => { GEN[p.id] = PATTERN_NOUNS.map(I).filter(Boolean).map(n => addItem({id: 'pat_' + p.id + '_' + n.id, kind: 'g', topic: 'gen', pic: n.pic, picOk: false,
  en: p.en(n.en), luo: n.luo ? p.luo(n.luo) : '', sure: n.sure, noun: n.id}).id); });
GEN.do = []; DOING.forEach(v => PERSONS.forEach((pe, k) => GEN.do.push(addItem({id: 'do_' + slug(v[0]) + '_' + k, kind: 'g', topic: 'gen', pic: '🏃', picOk: false,
  en: pe[0] + ' ' + v[0] + '.', luo: cap(pe[1] + v[1]) + '.', sure: true}).id)));
STORIES.forEach(st => st.qs.forEach((x, i) => { x.say = addItem({id: 'stq_' + st.id + '_' + i, kind: 'g', topic: 'gen', pic: '❓', en: x.q, luo: '', sure: true}).id; }));
Object.keys(NAMES).forEach(L => addItem({id: 'name_' + L.toLowerCase(), kind: 'g', topic: 'gen', pic: L, en: NAMES[L], luo: '', sure: true}));
SIGHT.forEach(g => { g.tf = []; g.pat.forEach((pt, k) => [].concat(...CVC.map(c => c.ids)).forEach(n => g.tf.push(addItem({id: 'swt_' + g.id + '_' + k + '_' + n.slice(4), kind: 'g', topic: 'gen',
  pic: I(n).pic, picOk: false, en: pt.replace('#', I(n).en), luo: '', sure: true, noun: n}).id))); });
TOPICS.gen = {code: 'gen', e: '🧩', en: 'Built sentences', luo: 'Weche maboyo', kind: 'g', ids: KIND.g.map(it => it.id)};


/* ---------- storage ---------- */
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
};
let S = LS.get('np2', null) || {profiles: [], cur: null, set: {openAll: false, sw: true}, edits: {}, added: []};
S.set = S.set || {openAll: false, sw: true}; S.edits = S.edits || {}; S.added = S.added || [];
S.helper = S.helper || {name: '', ok: false}; S.dev = S.dev || Math.random().toString(36).slice(2, 7);
/* Two marks (#174): S.lastSend = the last send the Worker confirmed (all of it arrived); “new” and “not sent yet” are measured
   against it only. S.lastFile = the last “💾 Save as a file” (a backup, not a send). Old np2 had one mark, lastExport, for both:
   it becomes the file mark; a missing lastSend is 0 (never confirmed), so work that was only saved in a file is sent once more. */
if (S.lastFile == null && S.lastExport) S.lastFile = S.lastExport;
(function migrate() {                       // keep corrections made in the first prototype
  const oe = LS.get('np_edits', null), oa = LS.get('np_added', null);
  if (oe && !S.migrated) { Object.keys(oe).forEach(k => { if (ITEMS[k] && !S.edits[k]) S.edits[k] = oe[k]; }); }
  if (oa && !S.migrated) oa.forEach(w => { if (w && w.en && !S.added.some(x => x.en === w.en)) S.added.push({pic: w.emoji || '⭐', en: w.en, luo: w.luo || ''}); });
  S.migrated = true;
})();
TOPICS.own = {code: 'own', e: '⭐', en: 'Our own words', luo: 'Wechewa', kind: 'w', ids: []};
function loadAdded() { (COMMUNITY.added || []).concat(S.added).forEach(w => { const id = 'own_' + slug(w.en); if (!ITEMS[id]) { addItem({id, kind: 'w', topic: 'own', pic: w.pic || '⭐', picOk: !!w.pic, en: w.en, luo: w.luo, sure: true, own: true}); TOPICS.own.ids.push(id); } }); }
loadAdded();
/* A save that failed (#154): the phone is full and localStorage refused np2. Kept in memory only, cleared by the next good
   save. The adults' pages say it at the top (render(), FULLW in app_views.js), a helper's save says “⚠ Not saved” instead of
   “Saved ✓” (savedToast()); children's screens show nothing. */
let SAVEFAIL = false;
const save = () => { const ok = LS.set('np2', S); SAVEFAIL = !ok; return ok; };
/* The stamp of helpers' work and sends (#151): only counts up, so a wrong device clock (empty battery: 2010) never makes
   new work look older than the last send or file. Never below either mark (old np2 has no lastStamp). Saved with the next save(). */
function stamp() { const t = Math.max(Date.now(), (+S.lastStamp || 0) + 1, (+S.lastSend || 0) + 1, (+S.lastFile || 0) + 1); S.lastStamp = t; return t; }
let helper = false;
const P = () => S.profiles.find(p => p.id === S.cur) || null;
const dir = () => (P() && P().dir) || 'en';
const luoOf = it => (S.edits[it.id] && S.edits[it.id].luo) || it.luo;
/* #226: some keyboards write ’ ‘ ʼ ` ´ where a person types the apostrophe of ng'. apos() turns exactly these five into '
   (the same list as APOS in tools/merge_contributions.py, #231) and nothing else. Only on what is typed: a typing task,
   the word search, a helper's Dholuo (correction, new word, “Correct is:”). Notes, English, names and stored texts stay
   as they are; the word search compares through apos() on both sides, so a stored ’ is still found. */
function apos(s) { return String(s == null ? '' : s).replace(/[\u2019\u2018\u02bc\u0060\u00b4]/g, "'"); }
const statusOf = it => S.edits[it.id] ? S.edits[it.id].status : it.chk || (it.sure ? 'base' : 'unsure');
const tText = it => dir() === 'en' ? it.en : luoOf(it);       // the language being learned
const nText = it => dir() === 'en' ? luoOf(it) : it.en;       // the language the learner already knows
const TT = (en, luo) => dir() === 'en' && luo ? `${esc(luo)}<small>${esc(en)}</small>` : esc(en);

/* ---------- sound ---------- */
let actx = null;
function beep(ok) {
  try { actx = actx || new (window.AudioContext || window.webkitAudioContext)();
    const t = actx.currentTime, seq = ok ? [[660, 0], [880, .12]] : [[220, 0], [180, .14]];
    seq.forEach(([f, d]) => { const o = actx.createOscillator(), g = actx.createGain(); o.frequency.value = f; o.type = 'sine';
      g.gain.setValueAtTime(.15, t + d); g.gain.exponentialRampToValueAtTime(.001, t + d + .25); o.connect(g); g.connect(actx.destination); o.start(t + d); o.stop(t + d + .26); });
  } catch (e) {}
}
const V = {en: null, sw: null, n: 0};
function initVoices() {
  try { const v = speechSynthesis.getVoices(); V.n = v.length;
    V.en = v.find(x => /^en[-_]KE/i.test(x.lang)) || v.find(x => /^en[-_](GB|UG|TZ|NG|ZA)/i.test(x.lang)) || v.find(x => /^en/i.test(x.lang)) || null;
    V.sw = v.find(x => /^sw/i.test(x.lang)) || null;
  } catch (e) {}
}
const hasTTS = () => typeof speechSynthesis !== 'undefined';
/* true only when the device really has an English voice (speechSynthesis alone can exist and stay silent) */
const hasEnVoice = () => hasTTS() && !!V.en;
if (hasTTS()) { initVoices(); try { speechSynthesis.onvoiceschanged = initVoices; } catch (e) {} }
let spk = 0;
function tts(text, lang) {
  return new Promise(res => { try {
    if (!hasTTS() || !text) return res(false);
    const v = lang === 'sw' ? V.sw : V.en; if (lang === 'sw' && !v) return res(false);
    speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = v ? v.lang : 'en-GB'; if (v) u.voice = v; u.rate = lang === 'sw' ? .7 : .8;
    let done = false; const fin = () => { if (!done) { done = true; res(true); } }; u.onend = fin; u.onerror = fin; setTimeout(fin, 1800 + text.length * 130); sndAt = Date.now(); speechSynthesis.speak(u);
  } catch (e) { res(false); } });
}
/* the text for the English device voice only (never shown or stored). #300: an apostrophe that does not stand between two
   letters (Achieng', 'home', ‘home’) or follows ng (ng'a, Ng'wonna) is left out, or the voice says "apostrophe"; What's,
   don't stay. Written with a function, not a look-behind: a browser that cannot read one (Safari before 16.4) would not
   start the app at all (one script), and tests/test_tts_apostrophe.py keeps look-behinds out of src/. */
const EN_LET = /\p{L}/u;
const cleanEn = s => s.replace(/\(([^)]*)\)/g, ', $1').replace(/\s*\/\s*/g, ', ').replace(/…/g, '')
  .replace(/['’‘]/g, (m, i, t) => EN_LET.test(t.charAt(i - 1)) && EN_LET.test(t.charAt(i + 1)) && !/ng$/i.test(t.slice(0, i)) ? m : '');
/* recordings: IndexedDB on the device + files shipped in audio/ */
const haveLocal = new Set(); let hosted = {luo: {}, en: {}}, curAudio = null, sndAt = 0;   // sndAt: when the last sound began (a recording after its file was there, or the device voice), for afterSound() (#248)
const EXT_MIME = {webm: 'audio/webm', m4a: 'audio/mp4', ogg: 'audio/ogg', mp3: 'audio/mpeg', wav: 'audio/wav'};
/* one IndexedDB database with one store 'a'. np_audio: the recordings of this device; np_guest (#314): the guest box of a
   super-helper's device for Dholuo, opened (and so made) only there. A database of its own, so nothing that reads
   DB.keys() (send, file, recScan, sendCount, the start) ever sees the box. */
const idb = name => ({ _p: null,
  open() { return this._p || (this._p = new Promise((res, rej) => { if (typeof indexedDB === 'undefined') return rej(new Error('no idb')); const r = indexedDB.open(name, 1); r.onupgradeneeded = () => r.result.createObjectStore('a'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); })); },
  async tx(mode, fn) { const db = await this.open(); return new Promise((res, rej) => { const t = db.transaction('a', mode), q = fn(t.objectStore('a')); t.oncomplete = () => res(q && q.result);
    const bad = e => rej(t.error || e && e.target && e.target.error || null);   // a request that fails before the transaction aborts: t.error is still null then, the request has the reason (#154: a full device)
    t.onerror = bad; t.onabort = bad; }); },
  get(k) { return this.tx('readonly', s => s.get(k)); }, put(k, v) { return this.tx('readwrite', s => s.put(v, k)); },
  del(k) { return this.tx('readwrite', s => s.delete(k)); }, keys() { return this.tx('readonly', s => s.getAllKeys()); }
});
const DB = idb('np_audio'), GDB = idb('np_guest');
const voiceUrl = (lang, id) => { const [ext, v] = String(hosted[lang][id]).split(':'); return 'audio/' + lang + '/' + id + '.' + ext + (v ? '?v=' + v : ''); };
const hasAudio = (id, l) => haveLocal.has(id + '|' + l) || !!(hosted[l] && hosted[l][id]);
function stopSound() { spk++; insStop(); try { if (curAudio) curAudio.pause(); } catch (e) {} try { if (hasTTS()) speechSynthesis.cancel(); } catch (e) {} }
function playBlob(blob) {
  return new Promise(res => { try { if (curAudio) { try { curAudio.pause(); } catch (e) {} }
    const url = URL.createObjectURL(blob), a = new Audio(url); curAudio = a; sndAt = Date.now(); a.onended = a.onerror = () => { URL.revokeObjectURL(url); res(true); }; a.play().catch(() => res(false));
  } catch (e) { res(false); } });
}
/* Microphone refused (#175). A super-helper's device is shared with children; once a child refuses the microphone, the
   browser remembers it for the site. micState() = 'denied' when the Permissions API says so or the last getUserMedia
   failed with NotAllowedError (in memory only), otherwise 'ok'. The newest answer wins: a getUserMedia that works again
   ("↻ Try again") ends it. Without the Permissions API (or when it throws) only the remembered error counts.
   Children then get no 🎙️ (the speak-after-me screen works as without a microphone), helpers a card that says how. */
let micNo = false;
const micState = () => micNo ? 'denied' : 'ok';
function micSet(no) { if (micNo === !!no) return; micNo = !!no;
  if (view === 'ses' && ses && ses.q[ses.i] && ses.q[ses.i].t === 'say') render(); refreshRec(); }
async function micAsk() {          // getUserMedia, remembering a refusal
  try { const s = await navigator.mediaDevices.getUserMedia({audio: true}); micSet(false); return s; }
  catch (e) { if (e && e.name === 'NotAllowedError') micSet(true); throw e; }
}
try { navigator.permissions.query({name: 'microphone'}).then(s => { const f = () => micSet(s.state === 'denied'); f(); s.onchange = f; }, () => {}); } catch (e) {}
async function audioBlob(id, lang) {           // the recording of an entry: this device first, then the published file
  const key = id + '|' + lang; let blob = null;
  if (haveLocal.has(key)) { const r = await DB.get(key); blob = r && r.blob; }
  if (!blob && hosted[lang] && hosted[lang][id]) { const ext = String(hosted[lang][id]).split(':')[0], r = await fetch(voiceUrl(lang, id)); if (r.ok) blob = new Blob([await r.blob()], {type: EXT_MIME[ext]}); }
  return blob;
}
async function playAudio(id, lang) {
  try { const k = spk, blob = await audioBlob(id, lang);
    if (k !== spk) return false;               // a newer sound started (or the screen changed) while the file was loading
    return blob ? await playBlob(blob) : false;
  } catch (e) { return false; }
}
/* ---------- spoken instructions (issue #135) ----------
   insPlay(list) plays instruction items one after another; list: [[item, ['luo', 'en']], …] = the languages to play,
   in order. Dholuo only as a recording (never the device voice), English as a recording or the device voice.
   While it plays, the screen's own sounds wait (insHeld() in sayEn/sayLuo); a tap anywhere stops it (never blocks). */
let insNow = null;
const insCan = (it, L) => !!it && (L === 'luo' ? hasAudio(it.id, 'luo') : canEn(it));
function insStop() { const n = insNow; insNow = null; if (n) n.end(); }
function insPlay(list) {
  list = list.map(([it, ls]) => [it, ls.filter(L => insCan(it, L))]).filter(x => x[0] && x[1].length);
  insStop(); if (!list.length) return false;
  let fin, step = () => {}, a = null, off = false;
  const n = insNow = {done: new Promise(r => fin = r)};
  n.end = () => { off = true; try { if (a) a.pause(); } catch (e) {} try { if (hasTTS()) speechSynthesis.cancel(); } catch (e) {} step(); fin(); };
  (async () => { try {
    for (const [it, ls] of list) for (const L of ls) {
      if (off) return;
      const b = hasAudio(it.id, L) ? await audioBlob(it.id, L) : null; if (off) return;
      if (b) { const url = URL.createObjectURL(b); a = new Audio(url);
        await new Promise(r => { step = r; a.onended = a.onerror = r; a.play().catch(r); }); URL.revokeObjectURL(url); a = null; }
      else if (L === 'en' && S.set.entts !== false && hasEnVoice()) await tts(cleanEn(it.en), 'en');
    }
  } catch (e) {} finally { if (insNow === n) insNow = null; fin(); } })();
  return true;
}
/* the screen's own sound waits for the instruction; true = drop it (a newer sound started or the screen changed) */
async function insHeld() { if (!insNow) return false; const k = spk; await insNow.done; return k !== spk; }
['pointerdown', 'touchstart', 'keydown'].forEach(e => document.addEventListener(e, () => { if (insNow) insStop(); }, {capture: true, passive: true}));
const canEn = it => !!it.en && (hasAudio(it.id, 'en') || (S.set.entts !== false && hasEnVoice()));
const canLuo = it => !!luoOf(it) && (hasAudio(it.id, 'luo') || (S.set.sw && !!V.sw));
const canT = it => dir() === 'en' ? canEn(it) : canLuo(it);
async function sayEn(it, text) { if (await insHeld()) return false; const k = spk;
  if (it && it.id && hasAudio(it.id, 'en') && await playAudio(it.id, 'en')) return true; if (S.set.entts === false || k !== spk) return false; return tts(cleanEn(text || (it && it.en) || ''), 'en'); }
const abcText = it => it.letter.toUpperCase() + '. ' + it.en + '.';
const sayAbc = it => { ++spk; return sayEn(it, abcText(it)); };
async function sayLuo(it) { if (await insHeld()) return false; const k = spk;
  if (hasAudio(it.id, 'luo') && await playAudio(it.id, 'luo')) return true; if (S.set.sw && V.sw && k === spk) return tts(luoOf(it), 'sw'); return false; }
const sayT = it => { ++spk; return dir() === 'en' ? sayEn(it) : sayLuo(it); };
async function sayBoth(it) { const k = ++spk; if (canLuo(it)) { await sayLuo(it); if (k !== spk) return; await wait(250); } if (k !== spk) return; await sayEn(it); }
function toast(m, ms) { const t = $('toast'); t.textContent = m; t.style.display = 'block'; clearTimeout(toast.t); toast.t = setTimeout(() => t.style.display = 'none', ms || 2600); }   // ms: a longer time for a long line
const savedToast = m => toast(SAVEFAIL ? '⚠ Not saved: this phone is full' : m);    // after save(): never “Saved ✓” when it failed (#154)

/* ---------- the reading-and-writing course, generated from LIT_SEQ ---------- */
const LG = s => (String(s).toLowerCase().match(/ng'|ng|ny|ch|dh|th|sh|[a-z]|'/g) || []);
function litUnits(stage, push) {
  const known = [];
  const bookLetters = bk => { const g = new Set(); let caps = false; bk.ids.forEach(id => { const t = I(id).luo; if (/[A-Z]/.test(t)) caps = true; LG(t.replace(/[^A-Za-z' ]/g, ' ')).forEach(x => x !== "'" && g.add(x)); }); return {g, caps}; };
  const placed = new Set(), pushBooks = (k, final) => BOOKS.forEach(bk => { if (placed.has(bk.id)) return; const {g, caps} = bookLetters(bk);
    if ((final || !caps) && [...g].every(x => k.includes(x))) { placed.add(bk.id); push({id: 'B_bk_' + bk.id, stage, kind: 'BK', book: bk, e: bk.e, en: 'Book: ' + bk.en, luo: 'Buk: ' + bk.luo, ids: bk.ids}); } });
  LIT_SEQ.forEach((l, i) => {
    known.push(l); const kw = I(KEYW[l]);
    push({id: 'B_l_' + slug(l.replace("'", 'x')), stage, kind: 'LT', l, known: known.slice(), e: l, en: 'letter ' + l, luo: l + (kw ? ' · ' + kw.luo : ''), ids: kw ? [kw.id] : []});
    if (i % 3 === 2 || i === LIT_SEQ.length - 1) { const fresh = LIT_SEQ.slice(i - (i % 3), i + 1);
      push({id: 'B_rv_' + slug(l.replace("'", 'x')), stage, kind: 'LR', known: known.slice(), fresh, e: '🔁', en: 'Read and write', luo: 'Som gi ndik: ' + fresh.join(' '), ids: []});
      pushBooks(known); }
  });
  CAPS.forEach((g, i) => push({id: 'B_cap' + i, stage, kind: 'CAP', letters: g.split(''), e: g[0], en: 'Capital letters', luo: 'Nyukta madongo: ' + g.split('').join(' '), ids: []}));
  pushBooks(LIT_SEQ, true);
  BOOKS.forEach(bk => { if (!placed.has(bk.id)) console.warn('book not readable with the course letters:', bk.id); });
  DIGITS.forEach((g, i) => push({id: 'B_num' + i, stage, kind: 'NUM', digits: g.split(''), e: g[0], en: 'Writing numbers', luo: 'Ndik namba: ' + g.split('').join(' '), ids: []}));
  [1, 2, 3].forEach(n => push({id: 'B_fl' + n, stage, kind: 'FL', known: LIT_SEQ.slice(), e: '📖', en: 'Read sentences', luo: 'Som weche ' + n, ids: []}));
}
function engUnits(stage, push) {
  ABC_PAIRS.forEach(pr => {
    push({id: 'B2_' + pr, stage, kind: 'EL', letters: pr.split(''), e: pr[0], en: pr.split('').join(' '), luo: pr.split('').map(c => I('abc_' + c).en).join(' · '), ids: pr.split('').map(c => 'abc_' + c)});
    CVC.filter(g => g.after === pr).forEach(g => push({id: 'B2_cvc_' + pr, stage, kind: 'CVC', e: I(g.ids[0]).pic, en: 'Read: ' + g.ids.slice(0, 3).map(x => I(x).en).join(' '), luo: 'Som Kisungu', ids: g.ids}));
  });
  SIGHT.forEach((g, i) => push({id: 'B2_' + g.id, stage, kind: 'SW', sw: g, e: '👁️', en: 'Little words ' + (i + 1), luo: g.ids.slice(0, 4).map(x => I(x).en).join(' '), ids: g.ids}));
  push({id: 'B_tricky', stage, kind: 'W', e: 'sh', en: 'sh ch th', luo: '', ids: TRICKY_IDS.slice(0, 7)});
  push({id: 'B_tricky2', stage, kind: 'W', e: 'ee', en: 'ee oo ng', luo: '', ids: TRICKY_IDS.slice(7)});
}

/* ---------- the path ---------- */
const PATH = [];
/* Lesson size grows along the course (issue #34, decided by Philipp, 6 Dec 2026): a word or phrase range (W, P, PL) with more
   items than its stage's size becomes ceil(n / size) nearly equal lessons (10 with size 6 → 5 + 5, never 1–2 items).
   About 4 screens per item: C 4 ≈ 19 screens, D/E 6 ≈ 25, F/G/H 8 ≈ 31. Each part's id is the start of its range
   (C_W_ani_0, C_W_ani_4); item ids never change. u.pool = the whole range: the choices of a part also come from the other
   part(s), so a child cannot solve by elimination (options()). Sentence units (S) are split the same way (12 sentences
   were 30 screens); dialogues, stories, PAT, DO stay whole. */
const LESSON_SIZE = {C: 4, D: 6, E: 6}, LESSON_SIZE_DEF = 8;
function lessonParts(stage, ids) {
  const k = Math.ceil(ids.length / (LESSON_SIZE[stage] || LESSON_SIZE_DEF)) || 1, out = [];
  for (let i = 0, o = 0; i < k; i++) { const m = Math.floor(ids.length / k) + (i < ids.length % k ? 1 : 0); out.push([o, ids.slice(o, o + m)]); o += m; }
  return out;
}
(function buildPath() {
  const used = new Set(), cnt = {};
  const title = (t, k) => { const x = k > 1 ? (/\d$/.test(t.en) ? ' · ' : ' ') + k : '';    // "Animals 2", "Sentences 1 · 2"
    return {en: t.en + x, luo: t.luo + x}; };
  const push = u => { u.e = tone(u.e); u.idx = PATH.length; PATH.push(u); return u; };
  STAGES.concat([{id: 'H', e: '🌟', en: 'Treasure of words', luo: 'Weche mang\'eny', sub: 'many more words'}]).forEach(st => {
    (PATH_SPEC[st.id] || []).forEach(tok => {
      const f = tok.split('|'), k = f[0];
      if (k === 'L') push({id: st.id + '_' + slug(f[1]), stage: st.id, kind: k, e: f[3], en: f[1], luo: f[2], ids: f[4].split(',')});
      else if (k === 'PW') push({id: 'B_pw' + f[1], stage: st.id, kind: 'PW', e: f[1] === '1' ? '〰️' : '➰', en: f[1] === '1' ? 'Lines' : 'Curves', luo: 'Ndiko mokwongo ' + f[1],
        shapes: f[1] === '1' ? ['sh_down', 'sh_across', 'sh_slant', 'sh_zigzag'] : ['sh_circle', 'sh_cup', 'sh_hump', 'sh_wave'], ids: []});
      else if (k === 'LIT') litUnits(st.id, push);
      else if (k === 'ENG') engUnits(st.id, push);
      else if (k === 'T') { const t = TOPICS[f[1]], n = cnt[k + f[1]] = (cnt[k + f[1]] || 0) + 1, tt = title(t, n);
        push({id: st.id + '_T_' + f[1] + '_' + f[2], stage: st.id, kind: k, e: '⌨️', en: 'Typing: ' + tt.en, luo: tt.luo, ids: t.ids.slice(+f[2], +f[3]), topic: t.code}); }
      else if (k === 'W' || k === 'P') { const t = TOPICS[f[1]], all = t.ids.slice(+f[2], +f[3]); all.forEach(x => used.add(x));
        lessonParts(st.id, all).forEach(([o, ids]) => { const n = cnt[k + f[1]] = (cnt[k + f[1]] || 0) + 1, tt = title(t, n);
          push({id: st.id + '_' + k + '_' + f[1] + '_' + (+f[2] + o), stage: st.id, kind: k, e: t.e, en: tt.en, luo: tt.luo, ids, topic: t.code, pool: ids.length < all.length ? all : undefined}); }); }
      else if (k === 'S') { const t = TOPICS[f[1]];                  // first part keeps the old id (E_S_s1), the next ones E_S_s1_6 …
        lessonParts(st.id, t.ids).forEach(([o, ids], i) => { const tt = title(t, i + 1);
          push({id: st.id + '_S_' + f[1] + (o ? '_' + o : ''), stage: st.id, kind: 'S', e: t.e, en: tt.en, luo: tt.luo, ids, pool: ids.length < t.ids.length ? t.ids : undefined}); }); }
      else if (k === 'PAT') { const p = PATTERNS.find(x => x.id === f[1]); push({id: st.id + '_PAT_' + p.id, stage: st.id, kind: 'PAT', e: '🧩', en: p.title, luo: p.luoT, pat: p, ids: []}); }
      else if (k === 'DO') push({id: st.id + '_DO', stage: st.id, kind: 'DO', e: '🏃', en: 'I am … you are …', luo: 'A… i… o…', ids: []});
      else if (k === 'PL') { const all = PL.slice(+f[1], +f[2]); all.forEach(x => used.add(x));
        lessonParts(st.id, all).forEach(([o, ids]) => { const tt = title(TOPICS.pl, cnt.PL = (cnt.PL || 0) + 1);
          push({id: st.id + '_PL_' + (+f[1] + o), stage: st.id, kind: 'W', e: '👥', en: tt.en, luo: tt.luo, ids, topic: 'pl', pool: ids.length < all.length ? all : undefined}); }); }
      else if (k === 'D') { const d = DIALOGS.find(x => x.id === f[1]); push({id: st.id + '_' + d.id, stage: st.id, kind: 'D', e: d.e, en: d.t, luo: d.l, dlg: d, ids: d.ids}); }
      else if (k === 'ST') { const s = STORIES.find(x => x.id === f[1]); push({id: st.id + '_' + s.id, stage: st.id, kind: 'ST', e: s.e, en: s.t, luo: s.l, story: s, ids: s.ids}); }
    });
    if (st.id === 'H') Object.values(TOPICS).forEach(t => {          // everything not placed above
      if (!['w', 'p'].includes(t.kind) || ['own', 'pl', 'cvc', 'tr'].includes(t.code)) return;
      const rest = t.ids.filter(x => !used.has(x));
      for (let i = 0; i < rest.length; i += 8) { const n = cnt[(t.kind === 'w' ? 'W' : 'P') + t.code] = (cnt[(t.kind === 'w' ? 'W' : 'P') + t.code] || 0) + 1, tt = title(t, n);
        push({id: 'H_' + t.code + '_' + i, stage: 'H', kind: t.kind === 'w' ? 'W' : 'P', e: t.e, en: tt.en, luo: tt.luo, ids: rest.slice(i, i + 8), topic: t.code}); }
    });
  });
})();
const ALL_STAGES = STAGES.concat([{id: 'H', e: '🌟', en: 'Treasure of words', luo: 'Weche mang\'eny', sub: 'many more words'}]);
/* Stages shown for this child (tiles on the path, badges on "Me"). Learners of Dholuo: without A, B, B2.
   Anyalo somo (dir 'en', start 'C', can read Dholuo, #133/#27): without A and B; B2 stays as an optional stage. */
const stagesFor = p => ALL_STAGES.filter(s => p.dir === 'en' ? !(p.start === 'C' && ['A', 'B'].includes(s.id)) : !['A', 'B', 'B2'].includes(s.id));
const firstIdx = st => PATH.findIndex(u => u.stage === st);
/* Reading and writing (stages B, B2) move on only when a lesson is secure: 2 stars, or 1 star after 3 tries (nobody gets stuck). */
const gated = u => u.stage === 'B' || u.stage === 'B2';
const passed = (p, u) => { const s = p.stars[u.id] || 0; return gated(u) ? s >= 2 || (s >= 1 && ((p.tries || {})[u.id] || 0) >= 3) : s >= 1; };
function frontier(p) { let f = firstIdx(p.start || 'A'); PATH.forEach(u => { if (passed(p, u) && u.idx + 1 > f) f = u.idx + 1; }); return Math.min(f, PATH.length - 1); }
const unlocked = (p, u) => S.set.openAll || u.idx <= frontier(p) + (gated(u) ? 0 : 1);

/* ---------- progress ---------- */
const IV = [0, 1, 2, 4, 8, 16, 32];
function grade(it, ok) {
  const p = P(); if (!p || !it || !ITEMS[it.id] || it.kind === 'syl' || it.kind === 'g') return;
  const r = p.prog[it.id] || {b: 0}; r.b = ok ? Math.min(r.b + 1, 6) : Math.max(r.b - 1, 0); r.d = dayN() + IV[r.b]; p.prog[it.id] = r;
}
/* Skills (issue #64, step 1): every graded answer counts for one skill. Nobody sees this yet; showing it waits for a design draft.
   One table, easy to change. Key: exercise type, or "type:kind" (ch), "arr:spell" / "arr:build".
   'text' = by the language of the text in the exercise: English → 'en', Dholuo → 'read'; no text at all (hear → tap the picture) → 'listen'. */
const SKILLS = ['listen', 'read', 'write', 'speak', 'en'];      // 👂 📖 ✍️ 🗣️ English words
const SKILL_OF = {
  'ch:first': 'listen',                                                              // hear the first sound, tap the picture
  'ch:cap': 'read', 'ch:name': 'read', 'ch:count': 'read', find: 'read', kb: 'read',
  write: 'write', type: 'write', 'arr:spell': 'write',                               // tracing counts only at the graded (free) level
  say: 'speak',                                                                      // right = the child recorded something
  q: 'en',                                                                           // story questions are English
  pick: 'text', tf: 'text', match: 'text', 'arr:build': 'text'
};
const SKILL_LAST = 50;                                           // p.skill[s].last: the last 50 answers, '1' right / '0' wrong, newest last
function skillOf(ex) {
  const s = SKILL_OF[ex.t + ':' + (ex.t === 'arr' ? (ex.spell ? 'spell' : 'build') : ex.kind)] || SKILL_OF[ex.t];
  if (s !== 'text') return s || null;
  const L = dir(), side = k => k === 't' ? L : k === 'n' ? (L === 'en' ? 'luo' : 'en') : k === 'l' ? 'en' : null;
  const langs = ex.t === 'tf' ? [ex.lang] : ex.t === 'pick' ? (ex.st ? [ex.st.a, ex.st.b] : ex.mode.split('>')).map(side).filter(Boolean) : [L];
  if (!langs.length) return 'listen';
  return (langs.includes(L) ? L : langs[0]) === 'en' ? 'en' : 'read';
}
function countSkill(ex, ok) {
  const p = P(), s = p && skillOf(ex); if (!s) return;
  p.skill = p.skill || {}; const r = p.skill[s] = p.skill[s] || {ok: 0, n: 0, last: ''};
  r.n++; if (ok) r.ok++; r.last = (r.last + (ok ? '1' : '0')).slice(-SKILL_LAST);
}
/* the due day of an item (#152): a date more than 32 days ahead (the largest interval) came from a clock that was ahead
   and counts as today, so the item is due and sorts with today's items; the stored date stays until the next grade() */
function dueDay(p, id, t) { const d = p.prog[id].d; t = t === undefined ? dayN() : t; return d > t + IV[IV.length - 1] ? t : d; }
const dueItems = p => { const t = dayN(); return Object.keys(p.prog).filter(id => ITEMS[id] && dueDay(p, id, t) <= t).map(I); };
const mastered = p => Object.keys(p.prog).filter(id => ITEMS[id] && p.prog[id].b >= 3).length;
/* Seeds 🌱 pay for effort, not for right answers (issue #63, decided in #39). All numbers in one place, to tune.
   lesson: every finished lesson (also 🔁 review) · first: extra the first time a lesson is finished ·
   kept: per item that was wrong and then right on its re-ask in the same lesson (💧 "you kept going"),
   not when most answers were wrong taps faster than fastMs · game: memory game done · duel: two-player win ·
   stage: seeds per plant stage – the stages come at a steady rhythm over the whole path (tuned for 256 lessons, about every 40;
   the path has 335 since #34 – re-tuned on the final structure, #39). */
const SEEDS = {lesson: 10, first: 5, kept: 1, fastMs: 1000, game: 5, duel: 5, sprout: 135, stage: 600};   // sprout ≈ 9 first lessons, so the idea is clear early; then one stage every 600
const PLANT = [['🌰', 'seed'], ['🌱', 'sprout'], ['🌿', 'plant'], ['🪴', 'young tree'], ['🌳', 'tree'], ['🌳🍊', 'fruit tree'], ['🌳🌳🌳', 'forest']].map((x, i) => [i && SEEDS.sprout + (i - 1) * SEEDS.stage, x[0], x[1]]);
const plantOf = n => PLANT.filter(x => n >= x[0]).pop();
/* lessons today (☀️ goal: 3). Nothing else counts across days (issue #63). */
function touchDay(p) { const d = dayN(); if (p.last !== d) { p.last = d; p.today = 0; } p.today = (p.today || 0) + 1; }
function badges(p) {
  const done = Object.keys(p.stars).length, m = mastered(p), stDone = id => { const us = PATH.filter(u => u.stage === id); return us.length && us.every(u => p.stars[u.id]); };
  return [['⭐', 'First lesson', done >= 1], ['🎒', '10 lessons', done >= 10], ['🏅', '50 lessons', done >= 50], ['🏆', '100 lessons', done >= 100],
    ['📗', '50 words', m >= 50], ['📘', '200 words', m >= 200], ['📚', '500 words', m >= 500], ['🎙️', 'I used my voice', (p.said || 0) >= 5], ['🤝', 'Played together', (p.duels || 0) >= 1]]
    .concat(stagesFor(p).map(s => [s.e, s.en + ' finished', stDone(s.id)]));
}
