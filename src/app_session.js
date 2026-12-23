/* ================= LESSONS: what a lesson contains + every exercise type ================= */
const grp = (a, n) => { const o = []; for (let i = 0; i < a.length; i += n) o.push(a.slice(i, i + n)); return o; };
const usable = it => !!it && (dir() === 'en' || !!luoOf(it));
const spellText = (it, lang) => (lang === 'en' ? it.en : luoOf(it)).replace(/^to /, '');
const spellable = (it, lang) => /^[A-Za-z']{2,9}$/.test(spellText(it, lang));
const graphemes = (s, lang) => lang === 'en' ? s.split('') : (s.match(/ng'|ny|ch|dh|th|sh|[a-z']/gi) || []);
const pk = (it, mode, pool, n, la) => ({t: 'pick', it, mode, pool, n: n || 4, la: !!la});
const arrSpell = (it, lang) => ({t: 'arr', it, lang, spell: true});
const arrBuild = (it, pool) => ({t: 'arr', it, pool});
/* sentence tiles: words without punctuation, so "you." and "you?" never compete; the end mark stays fixed in the answer line */
const bare = t => t.split(/\s+/).map(w => w.replace(/^["“(¿¡]+|[.,!?;:…"”)]+$/g, '')).filter(w => w && !/^[–—-]+$/.test(w));
const buildable = it => { const n = bare(tText(it)).length; return n >= 3 && n <= 9 && !!nText(it); };

function wordsSession(its, pool) {
  pool = pool || its;
  const q = [], hasN = it => !!nText(it), L = dir();
  grp(its, 4).forEach(g => { g.forEach(it => q.push({t: 'meet', it}));
    shuffle(g).forEach(it => q.push(pk(it, it.picOk ? (canT(it) ? 'a>p' : 'p>t') : (hasN(it) ? 't>n' : 'a>t'), pool))); });
  const m = its.filter(hasN); if (m.length >= 4) q.push({t: 'match', its: shuffle(m).slice(0, 4)});
  shuffle(its).forEach(it => q.push(pk(it, hasN(it) ? 'n>t' : (it.picOk ? 'p>t' : 'a>t'), pool)));
  shuffle(its.filter(it => spellable(it, L))).slice(0, 4).forEach(it => q.push(arrSpell(it, L)));
  shuffle(its).slice(0, 2).forEach(it => q.push({t: 'say', it}));
  return q;
}
function listenSession(all) {
  /* stage A is about hearing: an item without a voice is skipped, never shown as text instead */
  const its = all.filter(canT), q = [];
  if (its.length < 2) return q;
  grp(its, 3).forEach(g => { g.forEach(it => q.push({t: 'meet', it, noText: true})); shuffle(g).forEach(it => q.push(pk(it, 'a>p', its, 2))); });
  shuffle(its).forEach(it => q.push(pk(it, 'a>p', its, 4)));
  shuffle(its).slice(0, 2).forEach(it => q.push({t: 'say', it, noText: true}));
  return q;
}
function phraseSession(its, pool) {
  const q = []; pool = pool || its;
  grp(its, 4).forEach(g => { g.forEach(it => q.push({t: 'meet', it})); shuffle(g).forEach(it => q.push(pk(it, 't>n', pool))); });
  shuffle(its).forEach(it => q.push(pk(it, 'n>t', pool)));
  shuffle(its.filter(buildable)).slice(0, 4).forEach(it => q.push(arrBuild(it, pool)));
  shuffle(its).slice(0, 2).forEach(it => q.push({t: 'say', it}));
  return q;
}
function sentSession(its, light, pool) {
  const q = []; pool = pool || its;
  grp(its, 4).forEach(g => { if (!light) g.forEach(it => q.push({t: 'meet', it})); shuffle(g).forEach(it => q.push(buildable(it) ? arrBuild(it, pool) : pk(it, 't>n', pool))); });
  shuffle(its).slice(0, light ? 4 : 6).forEach(it => q.push(pk(it, 'n>t', pool)));
  return q;
}
function genPat(p) { return shuffle(GEN[p.id].map(I).filter(usable)).slice(0, 8); }
function genDo() { const vs = shuffle(DOING).slice(0, 4).map(v => slug(v[0])); return shuffle(GEN.do.map(I).filter(it => vs.some(v => it.id.startsWith('do_' + v + '_')) && usable(it))).slice(0, 12); }
function sessionFor(u) {
  const its = u.ids.map(I).filter(usable), pool = u.pool ? u.pool.map(I).filter(usable) : its;   // a split lesson: choices from the whole old unit (#34)
  switch (u.kind) {
    case 'L': return listenSession(its);
    case 'PW': return pwSession(u);
    case 'LT': return letterSession(u);
    case 'LR': return reviewLit(u);
    case 'CAP': return capSession(u);
    case 'NUM': return numSession(u);
    case 'FL': return fluencySession(u);
    case 'BK': return bookSession(u);
    case 'EL': return engLetterSession(u);
    case 'CVC': return cvcSession(u);
    case 'SW': return swSession(u);
    case 'W': return wordsSession(its, pool);
    case 'P': return phraseSession(its, pool);
    case 'S': return sentSession(its, false, pool);
    case 'PAT': { const g = genPat(u.pat); return g.slice(0, 2).map(it => ({t: 'meet', it})).concat(sentSession(g, true)); }
    case 'DO': { const g = genDo(); return g.slice(0, 3).map(it => ({t: 'meet', it})).concat(shuffle(g).map(it => pk(it, 't>n', g)), sentSession(g, true)); }
    case 'T': return shuffle(its.filter(it => /^[A-Za-z' ()-]+$/.test(tText(it)))).slice(0, 10).map(it => ({t: 'type', it}));
    case 'D': return shuffle(its).slice(0, 5).map(it => pk(it, 't>n', its)).concat(shuffle(its.filter(buildable)).slice(0, 3).map(it => arrBuild(it, its)));
    case 'ST': return u.story.qs.map(x => ({t: 'q', q: x.q, a: x.a, opts: x.opts, sayIt: I(x.say)})).concat(shuffle(its.filter(buildable)).slice(0, 4).map(it => arrBuild(it, its)));
  }
  return [];
}
/* Review 🔁 (issue #20): a task may only use what the child can already do – never by the item alone.
   Stage A/B child (learns English): hear → tap the picture (a>p); Dholuo reading (n>p, p>n, kb) only for words made of
   letters whose lesson it passed. English text and spelling only from stage C on (B2 passed, or started at C),
   or for learners of Dholuo (dir 'luo'). Letters (lt) and English letters (abc) come back as in their own lessons. */
function canDo(p) {
  const en = p.dir !== 'en' || frontier(p) >= firstIdx('C'), keys = p.dir !== 'en' ? [] : en ? LIT_SEQ.slice() : LIT_SEQ.filter(l => PATH.some(u => u.kind === 'LT' && u.l === l && passed(p, u)));
  return {en, keys, K: new Set(keys), rd: keys.length ? decWords(keys, true) : [], sh: sharedPics()};    // rd: picture words it can read (the choices); sh: unclear pictures (#25)
}
function reviewModes(p, it, can) {
  can = can || canDo(p);
  if (it.kind === 'lt') return ['lt'];
  if (it.kind === 'abc') return ['p>t'];                       // the same task as in its B2 lesson
  if (it.kind !== 'w') return can.en ? ['txt'] : [];
  const m = [];
  if (it.picOk && canT(it)) m.push('a>p');
  if (p.dir === 'en' && kidPic(it, can.sh) && can.rd.length >= 3 && decodable(it, can.K)) m.push('n>p', 'p>n', 'kb');   // #25: only clear pictures
  if (can.en) { m.push('a>t'); if (nText(it)) m.push('n>t'); if (it.picOk) m.push('p>t'); if (spellable(it, p.dir)) m.push('sp'); }
  return m;
}
/* due today and solvable by this child: the number on 🔁 and what the review draws from */
function reviewDue(p, can) {
  can = can || canDo(p);
  return dueItems(p).filter(it => (p.dir === 'en' || !!luoOf(it)) && reviewModes(p, it, can).length);
}
/* what one review takes (#159): the most overdue first (oldest date, then the lower box), up to 4 letters, 12 in all;
   a far date (clock was ahead, #152) counts as today (dueDay());
   shuffled before the stable sort, so items with the same date and box come in any order */
function reviewPick(p, can) {
  const t = dayN(), g = it => p.prog[it.id], d = it => dueDay(p, it.id, t), due = shuffle(reviewDue(p, can)).sort((a, b) => d(a) - d(b) || (g(a).b || 0) - (g(b).b || 0)),
    lts = due.filter(it => it.kind === 'lt').slice(0, 4);
  return lts.concat(due.filter(it => it.kind !== 'lt').slice(0, 12 - lts.length));
}
function reviewSession(p) {
  const can = canDo(p);
  return shuffle(reviewPick(p, can)).map(it => {
    if (it.kind === 'lt') { const l = it.luo, known = LIT_SEQ.slice(0, LIT_SEQ.indexOf(l) + 1), r = Math.random(), f = firstSound(l, 1)[0];
      if (r < .35) return Object.assign(findEx(l, known), {lt: it.id});
      if (r < .65 && f) return Object.assign(f, {lt: it.id});
      return W(l, 3, {lt: it.id}); }
    const pool = (TOPICS[it.topic] ? TOPICS[it.topic].ids.map(I) : KIND[it.kind] || []).filter(usable);
    if (it.kind === 'abc') return pk(it, 'p>t', KIND.abc);
    const c = reviewModes(p, it, can), m = c[Math.floor(Math.random() * c.length)];
    if (m === 'txt') return buildable(it) && Math.random() < .5 ? arrBuild(it, pool) : pk(it, 'n>t', pool);
    if (m === 'sp') return arrSpell(it, dir());
    if (m === 'kb') return {t: 'kb', it, keys: can.keys};
    if (m === 'n>p' || m === 'p>n') { const ws = can.rd.filter(x => x.id !== it.id).concat([it]); return pk(it, m, ws, Math.max(2, Math.min(4, ws.length)), 1); }   // choices the child can read
    return pk(it, m, pool);
  });
}

/* ---------- runner ---------- */
let ses = null;
function startSession(u, q, path) {      // path: a lesson opened from the path (#247)
  /* a choice task left with no other choice (look-alikes left out, #116) is left out: never a bad picture */
  for (let i = q.length - 1; i >= 0; i--) if (q[i].t === 'pick' && pickSt(q[i]).opts.length < 2) q.splice(i, 1);
  stopSound(); if (!q.length) { toast('Nothing to practise here yet'); return; }
  /* back to the path (#247): a lesson of the path that was not the child's next lesson (frontier) when it started comes
     back to its own stage with its node in view; the next lesson, the review, the reading check, Play's lists as before */
  /* ↻ on the result screen of a lesson whose finish has just opened another stage: still the new stage afterwards
     (`opened`, set by finishSession()); opened again from the path later, the lesson comes back to its own stage */
  const opened = view === 'res' && ses && ses.opened && ses.u && u && ses.u.id === u.id ? 1 : 0;
  ses = {u, q, i: 0, right: 0, graded: 0, miss: {}, seen: {}, kept: 0, fast: 0, ins: {}, back: path && !opened ? pathAt(u) : null, opened}; go('ses');
}
const pathAt = u => u && u.stage && P() && u.idx !== frontier(P()) ? {stage: u.stage, at: u.id} : null;
/* the path after a lesson (✕, the ways to the path on the result screen, the back key; #247) */
const pathCtx = () => ses && ses.back ? {stage: ses.back.stage, at: ses.back.at} : undefined;
function toPath() { go('home', pathCtx()); }
function exDone(ok, graded) {
  const ex = ses.q[ses.i]; clearTimeout(ses.timer);
  if (ex.it) ses.seen[ex.it.id] = ex.it;
  if (ex.lt && I(ex.lt)) { ses.seen[ex.lt] = I(ex.lt); if (graded !== false && !ok) ses.miss[ex.lt] = 1; }
  if (graded !== false) countSkill(ex, ok);
  if (ses.chk && ex.part && graded !== false) chkCount(ex, ok);
  if (graded !== false) { if (ok || !ex.first || ex.re) ses.graded++;   // #161: a wrong first reading of a new word costs no star
    if (ok) { ses.right++; if (ex.re) ses.kept++; } else { if (ex.it) ses.miss[ex.it.id] = 1; if (!ex.re && !ses.chk) ses.q.push(Object.assign({}, ex, {re: true, st: null})); } }
  ses.i++; stopSound();
  if (ses.chk) chkNext(ex);                // time up or the stop rule (reading check, app_write.js)
  if (ses.i >= ses.q.length) (ses.chk ? finishCheck() : finishSession()); else render();
}
function finishSession() {
  const p = P(), acc = ses.graded ? ses.right / ses.graded : 1, stars = acc >= .9 ? 3 : acc >= .7 ? 2 : 1;
  Object.values(ses.seen).forEach(it => grade(it, !ses.miss[it.id]));
  /* seeds for finishing, not for right answers (issue #63); +1 per item got right on its re-ask, unless the child mostly guessed */
  const old = ses.u && ses.u.id ? (p.stars[ses.u.id] || 0) : 0, guess = ses.fast * 2 > ses.graded;
  const gain = SEEDS.lesson + (ses.u && ses.u.id && !old ? SEEDS.first : 0), kept = guess ? 0 : ses.kept * SEEDS.kept;
  p.seeds = (p.seeds || 0) + gain + kept;
  /* the first booklet passed is its own moment (#162): passed by this finish, and no other booklet passed before */
  const bk = ses.u && ses.u.kind === 'BK' && dir() === 'en' && PATH.find(x => x.id === ses.u.id), bkWas = bk && passed(p, bk);
  const frWas = PATH[frontier(p)].stage;
  if (ses.u && ses.u.id) { p.stars[ses.u.id] = Math.max(old, stars); p.tries = p.tries || {}; p.tries[ses.u.id] = (p.tries[ses.u.id] || 0) + 1; }
  /* this finish moved the child's next lesson into another stage (the last lesson of a stage, also when it was not the
     frontier: from stage C on the lesson after it is open too): the path shows the new stage, as before #247 – the
     child should see what it has just opened */
  const frNow = PATH[frontier(p)].stage; if (frNow !== frWas && ses.u && frNow !== ses.u.stage) { ses.back = null; ses.opened = 1; }
  const firstBook = !!bk && !bkWas && passed(p, bk) && !PATH.some(x => x.kind === 'BK' && x !== bk && passed(p, x));
  touchDay(p); save(); keepStorage();      // ask the browser to keep the storage (#154, no prompt)
  ses.res = {stars, gain, kept, first: !old, goal: p.today === 3, firstBook}; beep(true); go('res');
}
function quitSession() { stopSound(); cancelSayRec(); const c = pathCtx(); ses = null; go('home', c); }

const HINT = {book: '📖', part: '⏱️', meet: '👀 👂', pick: '👆', arr: '🧩', match: '🔗', say: '🎙️', lintro: '🔤 👂', eintro: '🔤 👂', write: '✍️', type: '⌨️', q: '❓', ch: '👆', find: '🔍', blend: '🔗', kb: '⌨️', tf: '✅ ❌'};
/* a wrong tap on a choice very soon after the options appeared looks like guessing (no 💧 bonus then, never a penalty);
   in the reading check every fast tap is noted for the adult's “maybe guessed” (issue #110) */
function tapped(ok) { const fast = Date.now() - ses.t0 < SEEDS.fastMs; if (!ok && fast) ses.fast++; if (ses.chk) ses.q[ses.i].fast = fast; }
/* Spoken instructions (issue #135, data_ins.js): the line for each kind of exercise. The first time a kind appears in a
   session its line is played once, in the child's home language: learners of English (dir 'en') hear the Dholuo
   recording, learners of Dholuo the English (recording or device voice). No recording in the home language → silent.
   The hint symbol above the task plays it again. In the reading check only the part screens play (the task line, then
   “Tap as many as you can.” for a timed part), so no instruction eats the child's time.
   #302 (decided by Philipp, 11 Dec 2026): on the path English → Dholuo (dir 'luo': adults and older learners who read)
   nothing plays by itself; the hint symbol still plays the English line on a tap. */
function insKey(ex) {
  if (!ex) return null;
  if (ex.t === 'pick') { const st = pickSt(ex), hear = st.a === 'a' || st.a === 'la';
    return st.b === 'p' ? (hear ? 'tap_pic' : 'read_pic') : st.a === 'p' ? 'pic_word' : hear ? 'tap_word' : 'same'; }
  if (ex.t === 'ch') return {first: 'first', cap: 'cap', name: 'cap_name', count: 'count'}[ex.kind] || null;
  if (ex.t === 'write') return ex.lvl === 3 || ex.lvl === 'copy' ? 'write' : 'trace';
  return {meet: 'meet', arr: 'order', match: 'match', say: 'say', lintro: 'letter', eintro: 'letter', type: 'type', kb: 'kb', q: 'question',
    find: 'find', blend: 'blend', tf: 'tf', book: 'booklet'}[ex.t] || null;
}
const insHome = () => dir() === 'en' ? ['luo'] : ['en'];
function insList(ex) {          // [[item, languages]] that can be played for this screen (empty = silent)
  const ks = ex.t === 'part' ? [insKey(ses.q[ses.i + 1]), ex.secs ? 'check' : null] : [insKey(ex)];
  return ks.map(k => k && I('ins_' + k)).filter(it => it && insCan(it, insHome()[0])).map(it => [it, insHome()]);
}
function insSay() { const l = insList(cur()); if (!l.length) return; stopSound(); insPlay(l); }
function sesView(app) {
  const ex = ses.q[ses.i], ins = insList(ex), key = ex.t === 'part' ? 'part:' + ex.name : insKey(ex), hint = tone(HINT[ex.t] || '');
  /* #208: a screen speaks by itself once, when the child arrives at it (ses.fresh: the first drawing of this task). Every
     exercise that speaks when it is drawn asks only this. Drawing the same task again – after a helper's “Save”, “✓ Keep”,
     “Cancel”, a closed sheet or the contribution menu, quick edit, another copy of the app saving – starts no sound;
     🔊 and what is spoken after an answer are unchanged. A re-asked task and ↻ (a new session) arrive anew. */
  ses.fresh = ses.ti !== ses.i;
  if (ses.fresh) { ses.ti = ses.i; ses.t0 = Date.now(); window.scrollTo(0, 0); }   // a new task opens at the top (#211: after ▶ was scrolled into view the next one opened with its question cut off)
  app.innerHTML = `<div class="sx"><div class="sxtop"><button class="x" onclick="quitSession()" aria-label="Stop">${icon('close', '✕')}</button>
    <div class="bar">${ses.chk && ses.partEnd ? `<i class="tick" style="animation-duration:${Math.max(0, (ses.partEnd - Date.now()) / 1000)}s"></i>` : `<i style="width:${Math.round(100 * ses.i / ses.q.length)}%"></i>`}</div>${ins.length ? `<button class="hint" onclick="insSay()" aria-label="What to do">${hint}</button>` : `<span class="hint">${hint}</span>`}${ses.chk ? '' : '<button class="km" onclick="kmOpen()" aria-label="Helpers">' + icon('edit', '✎') + ' Jokony</button>'}</div>
    <div id="exb" class="exb"></div></div>`;
  if (dir() === 'en' && ins.length && key && !ses.ins[key] && (!ses.chk || ex.t === 'part')) { ses.ins[key] = 1; insPlay(ins); }   // before the task: its own sounds wait
  EX[ex.t](ex, $('exb'));
}
/* Digits are taught in the NUM lessons of stage B (issue #26). Before a child has reached the NUM lesson of a number's
   digits, the number words 1–10 show that many dots (rows of five), not the digit: stage A, the review 🔁, two players.
   Learners of Dholuo (dir 'luo') and children who started after those lessons know digits. */
function digitsKnown(s, p) {
  if (!p || p.dir !== 'en') return true;
  const f = frontier(p);
  return [...s].every(d => { const u = PATH.find(x => x.kind === 'NUM' && x.digits.includes(d)); return !u || f > u.idx; });
}
const qtyOf = it => it.topic === 'num' && /^([1-9]|10)$/.test(it.pic) && !digitsKnown(it.pic, P()) ? +it.pic : 0;
const qtyH = (n, cls) => { const rows = n > 5 ? [5, n - 5] : [n];
  return `<div class="pic qty ${cls || ''}"><svg viewBox="0 0 50 ${rows.length * 10}" aria-hidden="true">${rows.map((k, r) =>
    Array.from({length: k}, (_, i) => `<circle cx="${25 - (k - 1) * 5 + i * 10}" cy="${r * 10 + 5}" r="4"/>`).join('')).join('')}</svg></div>`; };
const picH = (it, cls) => { const txt = [...it.pic].length > 2 && /^[\w½=']+$/.test(it.pic);   // text as a picture: --n lets a choice card size it to fit
  return qtyOf(it) ? qtyH(qtyOf(it), cls) : `<div class="pic ${cls || ''} ${txt ? 'txt' : ''} ${/^[0-9]+$/.test(it.pic) ? 'dig' : ''}"${txt ? ` style="--n:${[...it.pic].length}"` : ''}>${emo(it.pic, it)}</div>`; };
const pen = it => helper && QUICK && ITEMS[it.id] ? `<button class="pen" onclick="openEdit('${it.id}','lesson')" aria-label="Correct">✎</button>` : '';   // only with "quick edit" on
const nextBtn = (fn, lab, cls) => `<button class="go${cls ? ' ' + cls : ''}" onclick="${fn}" aria-label="Next">${lab || icon('next', '▶')}</button>`;
/* under the choices: the feedback line and ▶ (after a wrong tap) keep their place from the start, hidden (`ghost`) until
   needed, so nothing moves after a tap and a quick second tap hits the same card (#31). The placeholder holds what the
   button holds (the icon or the emoji, #275): equally high on every device by construction, whatever its font for ▶ */
const ansArea = (lock, good, fb) => `<div class="fbz">${fb ? `<div class="fb ${lock ? (good ? 'ok' : 'no') : 'ghost'}" ${lock ? '' : 'aria-hidden="true"'}>${fb}</div>` : ''}${lock && !good ? nextBtn('exDone(false)') : `<div class="go ghost" aria-hidden="true">${icon('next', '▶')}</div>`}</div>`;
/* #211: where the place of ▶ is still below the window (a lower window than the layout is made for, a long feedback line),
   ▶ is brought into view when it appears: after a wrong tap on a choice, after a finished letter introduction (#195)
   or one the child cannot finish (#212, `showNext()` in app_write.js) */
function goInView() { const b = document.querySelector('#exb button.go'); if (!b) return null;
  const r = b.getBoundingClientRect(); if (r.bottom > window.innerHeight) window.scrollBy({top: r.bottom + 16 - window.innerHeight, behavior: 'smooth'});
  return b; }
const ghostIf = off => off ? ' ghost" aria-hidden="true" tabindex="-1' : '';   // inside class="…": hidden, but keeps its space
/* #326: two choices are the same when they differ only in case or in the marks . ! ? at the end ("Amosi!" and "Amosi.") */
const sameKey = v => typeof v === 'string' ? v.trim().replace(/[.!?]+$/, '').trim().toLowerCase() : v;
function val(it, k) { return k === 'p' ? it.pic : k === 't' ? tText(it) : k === 'n' ? nText(it) : k === 'l' ? it.letter : k === 'a' ? tText(it) : k === 'la' ? luoOf(it) : ''; }
function resolveMode(ex) {
  let [a, b] = ex.mode.split('>'); const it = ex.it, n = !!nText(it);
  if (a === 'a' && !canT(it)) a = 't';
  if (a === 'la' && !canLuo(it)) a = 'n';
  if (b === 'p' && !it.picOk) b = n && a !== 'n' ? 'n' : 't';
  if (b === 'n' && !n) b = 't';
  if (a === 'n' && !n) a = it.picOk && b !== 'p' ? 'p' : 't';
  if (a === b) a = a === 't' ? (it.picOk ? 'p' : n ? 'n' : 't') : (it.picOk ? 'p' : 't');
  return [a, b];
}
/* the choices: first from pool, then from the item's topic and its whole kind (keep: optional filter for those, e.g. only
   clear pictures, #25/#116). Where a picture is shown (prompt or choices), no two look-alike pictures meet (#116). */
function options(it, a, b, pool, n, keep) {
  const v0 = sameKey(val(it, b)), p0 = sameKey(val(it, a)), seen = new Set([v0]), out = [it], dots = b === 'p' && !!qtyOf(it), look = a === 'p' || b === 'p';   // dots: only dots around it (#26)
  const all = (TOPICS[it.topic] ? TOPICS[it.topic].ids.map(I) : []).concat(KIND[it.kind] || []).filter(x => !keep || keep(x));
  for (const x of shuffle((pool || []).filter(usable)).concat(shuffle(all.filter(usable)))) {
    if (out.length >= n) break; const v = sameKey(val(x, b));
    if (!v || seen.has(v) || x.id === it.id || sameKey(val(x, a)) === p0 || (b === 'p' && !x.picOk) || (dots && !qtyOf(x)) || (look && out.some(y => lookAlike(x, y)))) continue;
    seen.add(v); out.push(x);
  }
  return shuffle(out);
}
/* a stage-B reading task (pk(…, 1)) of a word: more pictures only clear ones (kidPic, #25); text choices only from the pool
   (words the child can read) */
function pickSt(ex) {
  if (ex.st) return ex.st;
  const [a, b] = resolveMode(ex), sh = ex.la && ex.it.kind === 'w' && sharedPics(), keep = ex.only ? () => false : sh ? (b === 'p' ? x => kidPic(x, sh) : () => false) : null;   // only: choices only from the pool (#160)
  return ex.st = {a, b, opts: options(ex.it, a, b, ex.pool, ex.n, keep), sel: -1};
}
/* #213: the Dholuo a learner of English reads to tap its picture (a stage-B reading task, pk(…, 1): letter lessons, reviews,
   booklets, the review 🔁, the reading check) is big and in the handwriting style, dark: a word as big as fits on one line
   (lg, then the size of the key word 34 px, then md), a line with spaces md and wrapping, as on a writing screen. */
const READ_SZ = ['lg', 'kw', 'md'];
const readH = s => `<div class="rdw">${H(s, /\s/.test(s.trim()) ? 'md ln' : 'lg')}</div>`;
function readFit(el) {
  const w = el.querySelector('.rdw .hand'); if (!w || w.classList.contains('ln')) return;
  for (let i = 1; i < READ_SZ.length && w.offsetWidth > w.parentNode.clientWidth; i++) w.className = 'hand ' + READ_SZ[i];
  if (w.offsetWidth > w.parentNode.clientWidth) w.classList.add('ln');   // still too wide (none today): it wraps
}
function sayPrompt(ex) {
  const it = ex.it, a = ex.st.a;
  if (ex.mode === 'a>l') return sayAbc(it);
  if (a === 'la') { ++spk; return sayLuo(it); }
  return sayT(it);
}
/* #30 “every tap teaches”: the new sounds play only with a Dholuo recording (never the device voice for Dholuo) and never
   in the reading check. tapSound(it, ms): the sound of a tapped tile, key or letter (ms: after the beep) */
const hasLuo = it => !!it && hasAudio(it.id, 'luo');
function tapSound(it, ms) { if (!ses || ses.chk || !hasLuo(it)) return; const k = ++spk;
  if (!ms) return sayLuo(it);
  return new Promise(r => setTimeout(() => { if (k === spk && view === 'ses') sayLuo(it).then(r, r); else r(false); }, ms)); }
/* #248: after a right answer the screen goes on when the sound the answer started (snd: the promise of sayLuo, sayEn,
   sayBoth …, which ends with the sound; two sounds in a row are one promise) has ended plus ANS_SND.gap, never earlier
   than `min` (the fixed time before #248), at the latest ANS_SND.max after the answer (a broken file, a voice that
   never reports its end). A newer sound (spk) ends the wait for the old one. Nothing played (no snd, or it resolves at
   once) and the reading check (its pace must not depend on recordings, #110): `min`, as before. The same when no sound
   has begun by `min` (sndAt: a published recording whose file is still loading on a connection that hangs): the long
   wait is for a sound a child hears, never for a file; without this every right answer sat 8 s in silence (found by
   the review). fn checks, as before, that the screen is still the current one; the timer is ses.timer, so exDone()
   and the reading check clear it. */
const ANS_SND = {gap: 300, max: 8000};
function afterSound(snd, min, fn) {
  const me = ses, at = ses.i, t0 = Date.now(), k = spk; let end = 0;
  if (!snd || ses.chk) { me.timer = setTimeout(fn, min); return; }
  const fin = () => { end = end || Date.now(); }; Promise.resolve(snd).then(fin, fin);
  const tick = () => { if (ses !== me || ses.i !== at) return;
    const now = Date.now(); if (!end && spk !== k) end = now;
    const due = Math.min(end ? Math.max(t0 + min, end + ANS_SND.gap) : sndAt >= t0 ? Infinity : t0 + min, t0 + Math.max(min, ANS_SND.max));
    if (now >= due) fn(); else me.timer = setTimeout(tick, Math.min(100, due - now)); };
  me.timer = setTimeout(tick, min);
}
const EX = {
  meet(ex, el) {
    const it = ex.it, both = dir() === 'en' && (ex.noText || ex.read), big = ex.read ? luoOf(it) : tText(it), small = ex.read ? it.en : nText(it);
    el.innerHTML = `<div class="card">${pen(it)}${picH(it, 'xl')}
      ${ex.noText ? '' : `<div class="tt">${esc(big)}</div><div class="nt">${esc(small)}</div>`}
      <div class="spk2">${dir() === 'en' && canLuo(it) ? `<button class="spk luo-b" onclick="spk++;sayLuo(I2())">${icon('listen', '🔊')}<small>Dholuo</small></button>` : ''}
        ${canEn(it) ? `<button class="spk" onclick="spk++;sayEn(I2())">${icon('listen', '🔊')}<small>English</small></button>` : ''}
        ${dir() === 'luo' && canLuo(it) ? `<button class="spk luo-b" onclick="spk++;sayLuo(I2())">${icon('listen', '🔊')}<small>Dholuo</small></button>` : ''}</div>
      </div>${nextBtn('exDone(true,false)')}`;
    if (ses.fresh) { if (both) sayBoth(it); else sayT(it); }
  },
  pick(ex, el) {
    const st = pickSt(ex), it = ex.it, lock = st.sel >= 0, good = lock && val(st.opts[st.sel], st.b) === val(it, st.b), rd = st.a === 'n' && ex.la && dir() === 'en';   // Dholuo to read (#213)
    const prompt = st.a === 'a' || st.a === 'la' ? `<button class="bigspk" onclick="sayPrompt(cur())">${icon('listen', '🔊')}</button>` :
      st.a === 'p' ? picH(it, 'xl') : st.a === 'l' ? `<div class="glyph">${esc(it.letter)}</div>` :
      `${it.picOk && st.b !== 'p' && it.kind === 'w' ? picH(it, 'md') : ''}${rd ? readH(val(it, 'n')) : `<div class="${st.a === 't' ? 'tt' : 'nt big'}">${esc(val(it, st.a))}</div>`}${st.a === 't' && canT(it) ? `<button class="spk${ghostIf(ex.silent && !lock)}" onclick="sayT(I2())">${icon('listen', '🔊')}</button>` : ''}`;
    el.innerHTML = `<div class="card prompt">${pen(it)}${prompt}</div>
      <div class="opts ${st.b === 'p' || st.b === 'l' ? 'pics' : ''} n${st.opts.length}">${st.opts.map((o, i) => {
        let c = 'opt'; if (lock) { if (val(o, st.b) === val(it, st.b)) c += ' good'; else if (i === st.sel) c += ' bad'; }
        return `<button class="${c}" onclick="X.pick(${i})">${st.b === 'p' ? picH(o) : st.b === 'l' ? `<span class="lt">${esc(o.letter)}</span>` : esc(val(o, st.b))}</button>`; }).join('')}</div>
      ${ansArea(lock, good, `${it.picOk ? emo(it.pic, it) + ' ' : ''}<b>${esc(it.letter ? it.letter.toUpperCase() + ' · ' + it.en : tText(it) || luoOf(it))}</b>${nText(it) && tText(it) && !it.letter ? ' = ' + esc(nText(it)) : ''}`)}`;
    if (rd) readFit(el);
    if (ses.fresh && !lock && !ex.silent && (st.a === 'a' || st.a === 'la' || st.a === 't')) sayPrompt(ex);
  },
  q(ex, el) {
    if (!ex.st) ex.st = {opts: shuffle(ex.opts), sel: -1};
    const st = ex.st, lock = st.sel >= 0, good = lock && st.opts[st.sel] === ex.a;
    el.innerHTML = `<div class="card prompt"><div class="tt">${esc(ex.q)}</div><button class="spk" onclick="spk++;sayEn(cur().sayIt,cur().q)">${icon('listen', '🔊')}</button></div>
      <div class="opts">${st.opts.map((o, i) => `<button class="opt ${lock ? (o === ex.a ? 'good' : i === st.sel ? 'bad' : '') : ''}" onclick="X.q(${i})">${esc(o)}</button>`).join('')}</div>
      ${ansArea(lock, good)}`;
  },
  arr(ex, el) {
    const it = ex.it, lang = ex.lang || dir();
    if (!ex.st) {
      const target = ex.spell ? spellText(it, lang) : tText(it), parts = ex.parts || (ex.spell ? (lang === 'luo' ? LG(target) : graphemes(target.toLowerCase(), lang)) : bare(target));
      let extra = [];
      if (ex.extra === 'syl') extra = shuffle(KIND.syl.map(x => x.luo).filter(x => !parts.includes(x) && LG(x).every(g => !ex.known || ex.known.includes(g)) && LG(x).some(g => LG(parts.join('')).includes(g)))).slice(0, 2);
      else if (ex.spell) extra = shuffle((ex.known || 'aeioumnrtklsd'.split('')).filter(c => !parts.includes(c))).slice(0, 2);
      else { const lc = parts.map(w => w.toLowerCase()), k0 = sameKey(nText(it));
        // no tile from an entry whose prompt looks the same: Amosi. asks for “I greet you”, so not “Hello” (Amosi!) (#326)
        (KIND[it.kind] || []).forEach(x => { if (x.id !== it.id && sameKey(nText(x)) === k0) lc.push(...bare(tText(x)).map(w => w.toLowerCase())); });
        extra = shuffle([].concat(...(ex.pool || []).filter(x => x.id !== it.id).map(x => bare(tText(x)))).filter(w => !lc.includes(w.toLowerCase()))).filter((w, i, a) => a.findIndex(v => v.toLowerCase() === w.toLowerCase()) === i).slice(0, 2); }
      ex.st = {parts, tiles: shuffle(parts.concat(extra)), sel: [], miss: 0, show: false, bad: false, full: ex.spell || ex.parts ? '' : target, pm: ex.spell || ex.parts ? '' : (target.match(/[.!?…]+["”]?$/) || [''])[0]};
    }
    const st = ex.st, j = ex.spell ? '' : ' ';
    const prompt = ex.spell ? `${picH(it, 'lg')}${lang === 'en' && nText(it) && dir() === 'en' ? `<div class="nt big">${esc(nText(it))}</div>` : ''}${lang === 'luo' && dir() === 'luo' ? `<div class="nt big">${esc(it.en)}</div>` : ''}`
      : `${it.picOk ? picH(it, 'md') : ''}<div class="nt big">${esc(nText(it))}</div>`;
    el.innerHTML = `<div class="card prompt">${pen(it)}${prompt}${(lang === 'en' ? canEn(it) : canLuo(it)) && ex.spell ? `<button class="spk" onclick="X.arrSay()">${icon('listen', '🔊')}</button>` : ''}</div>
      <div class="slots ${ex.spell ? 'sp' : ''} ${st.bad ? 'shake' : ''}">${st.show || st.ok && st.full ? `<span class="ans">${esc(st.full || st.parts.join(j))}</span>` : (st.sel.map((k, n) => `<button class="tile on" onclick="X.arrOut(${n})">${esc(st.tiles[k])}</button>`).join('') || '<span class="ph">…</span>') + (st.pm ? `<span class="pm">${esc(st.pm)}</span>` : '')}</div>
      <div class="tiles ${ex.spell ? 'sp' : ''}">${st.tiles.map((t, k) => `<button class="tile ${st.sel.includes(k) ? 'used' : ''}" onclick="X.arrIn(${k})">${esc(t)}</button>`).join('')}</div>
      ${st.show ? nextBtn('exDone(false)') : ''}`;
    if (ex.spell && ses.fresh) X.arrSay();
  },
  match(ex, el) {
    if (!ex.st) ex.st = {L: shuffle(ex.its), R: shuffle(ex.its), a: -1, done: {}, miss: 0, bad: -1};
    const st = ex.st;
    el.innerHTML = `<div class="match"><div>${st.L.map((it, i) => `<button class="opt ${st.done[it.id] ? 'good' : ''} ${st.a === i ? 'sel' : ''}" onclick="X.mL(${i})">${it.picOk ? emo(it.pic, it) + ' ' : ''}${esc(tText(it))}</button>`).join('')}</div>
      <div>${st.R.map((it, i) => `<button class="opt luo ${st.done[it.id] ? 'good' : ''} ${st.bad === i ? 'bad' : ''}" onclick="X.mR(${i})">${esc(nText(it))}</button>`).join('')}</div></div>`;
  },
  say(ex, el) {
    const it = ex.it; ex.st = ex.st || {state: 'idle'};
    const st = ex.st, mic = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder) && micState() !== 'denied';   // refused once: as without a microphone (#175)
    el.innerHTML = `<div class="card">${picH(it, 'lg')}${ex.noText ? '' : `<div class="tt">${esc(tText(it))}</div><div class="nt">${esc(nText(it))}</div>`}
      <div class="sayrow"><button class="bigspk sm" onclick="sayT(I2())">${icon('listen', '🔊')}</button>
      ${mic ? `<button class="bigspk sm rec ${st.state === 'rec' ? 'on' : ''}" onclick="X.sayRec()">${st.state === 'rec' ? icon('stop', '⏹') : icon('record', '🎙️')}</button>` : ''}
      ${st.blob ? `<button class="bigspk sm mine" onclick="playBlob(cur().st.blob)">▶</button>` : ''}</div></div>${nextBtn('X.sayNext()', '✓')}`;
    if (ses.fresh) sayT(it);
  },
  type(ex, el) {
    const it = ex.it; ex.st = ex.st || {miss: 0, show: false};
    el.innerHTML = `<div class="card prompt">${picH(it, 'lg')}<div class="nt big">${esc(nText(it) || '')}</div><button class="spk" onclick="sayT(I2())">${icon('listen', '🔊')}</button>
      ${ex.st.show ? `<div class="tt">${esc(tText(it))}</div>` : ''}</div>
      <input id="tin" class="tin" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="⌨️" onkeydown="if(event.key==='Enter')X.type()">
      ${nextBtn('X.type()', '✓')}`;
    const i = $('tin'); try { i.focus(); } catch (e) {}
    if (ses.fresh) sayT(it);
  }
};
const cur = () => ses.q[ses.i];
const I2 = () => cur().it;
const norm = s => apos(s).toLowerCase().replace(/\([^)]*\)/g, '').replace(/^to /, '').replace(/[^a-z0-9' ]/g, ' ').replace(/\s+/g, ' ').trim();
const X = {
  pick(i) {
    const ex = cur(), st = ex.st; if (st.sel >= 0) return; st.sel = i;
    const ok = val(st.opts[i], st.b) === val(ex.it, st.b), me = ses, at = ses.i; tapped(ok); beep(ok); render(); if (!ok) goInView();
    let snd = null;
    if (ex.mode === 'a>l') snd = sayPrompt(ex); else if ((st.a === 'la' || ex.la) && canLuo(ex.it)) { ++spk; snd = sayLuo(ex.it); }
    else if (!ok && !ses.chk && st.a === 'a' && st.b === 'p' && dir() === 'en' && hasLuo(ex.it)) sayBoth(ex.it);   // #30: wrong, as on the meet screen
    else if (ex.it.en) snd = sayT(ex.it);
    const go = () => { if (ses === me && ses.i === at && view === 'ses') exDone(ok); };
    if (ok) afterSound(snd, 1500, go); else if (ses.chk) ses.timer = setTimeout(go, 900);   // #248: right, after the answer's sound
  },
  q(i) { const ex = cur(), st = ex.st; if (st.sel >= 0) return; st.sel = i; const ok = st.opts[i] === ex.a, me = ses, at = ses.i; tapped(ok); beep(ok); render(); if (!ok) goInView();
    if (ok) ses.timer = setTimeout(() => { if (ses === me && ses.i === at && view === 'ses') exDone(true); }, 1100); },
  arrSay() { const ex = cur(); ++spk; return (ex.lang || dir()) === 'en' ? sayEn(ex.it) : sayLuo(ex.it); },
  arrIn(k) {
    const ex = cur(), st = ex.st; if (st.show || st.sel.includes(k) || st.sel.length >= st.parts.length) return; st.sel.push(k); st.bad = false;
    if (st.sel.length === st.parts.length) {
      const j = ex.spell ? '' : ' ', ok = st.sel.map(x => st.tiles[x]).join(j) === st.parts.join(j), me = ses, at = ses.i;
      beep(ok);
      if (ok) { st.ok = true; render(); afterSound(X.arrSay(), 1400, () => { if (ses === me && ses.i === at && view === 'ses') exDone(st.miss === 0); }); return; }   // #248
      st.miss++; st.bad = true; render();
      ses.timer = setTimeout(() => { if (ses !== me || ses.i !== at) return; st.sel = []; st.bad = false; if (st.miss >= 2) { st.show = true; X.arrSay(); } render(); }, 800); return;
    }
    render();
    if (ex.spell && (ex.lang || dir()) === 'luo') { const t = st.tiles[k]; tapSound(LG(t).length > 1 ? sylItem(t) : lsound(t)); }   // #30: a Dholuo tile says its syllable or letter (not the tap that completes the word: the word)
  },
  arrOut(n) { const st = cur().st; if (st.show || st.sel.length === st.parts.length) return; st.sel.splice(n, 1); render(); },
  mL(i) { const st = cur().st; if (st.done[st.L[i].id]) return; st.a = i; st.bad = -1; sayT(st.L[i]); render(); },
  mR(i) {
    const st = cur().st; if (st.a < 0 || st.done[st.R[i].id]) return;
    if (st.R[i].id === st.L[st.a].id || sameKey(nText(st.R[i])) === sameKey(nText(st.L[st.a]))) { st.done[st.L[st.a].id] = 1; st.done[st.R[i].id] = 1; st.a = -1; beep(true); } else { st.miss++; st.bad = i; beep(false); }
    render();
    if (st.L.every(x => st.done[x.id])) { const me = ses, at = ses.i; ses.timer = setTimeout(() => { if (ses === me && ses.i === at) exDone(st.miss === 0); }, 700); }
  },
  async sayRec() {
    const ex = cur(), st = ex.st;
    if (st.state === 'rec') { try { sayMR.stop(); } catch (e) {} return; }
    stopSound();
    try {
      const stream = await micAsk(), mr = new MediaRecorder(stream), chunks = [];
      sayMR = mr; mr.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
      mr.onstop = () => { stream.getTracks().forEach(t => t.stop()); if (sayMR !== mr) return; sayMR = null; st.state = 'idle'; st.blob = new Blob(chunks, {type: mr.mimeType || 'audio/webm'});
        const p = P(); if (p) { p.said = (p.said || 0) + 1; save(); } if (view === 'ses' && cur() === ex) { render(); playBlob(st.blob); } };
      st.state = 'rec'; mr.start(); setTimeout(() => { try { if (mr.state === 'recording') mr.stop(); } catch (e) {} }, 8000); render();
    } catch (e) { if (micState() !== 'denied') toast('🎙️ ✗'); }   // refused: micAsk() drew the screen again without 🎙️, no toast
  },
  sayNext() { const ex = cur(); cancelSayRec(); if (navigator.mediaDevices && window.MediaRecorder && micState() !== 'denied') countSkill(ex, !!(ex.st && ex.st.blob)); exDone(true, false); },   // 🗣️ only where the device can record
  syl(s) { const ex = cur(), it = I('syl_' + s) || (ex && ex.l && slug(ex.l) === s ? I(ltId(ex.l)) : null);   // the first button of a letter introduction is the letter itself: a vowel is a syllable, a consonant has its own sound (lt_…)
    if (!it) return; ++spk; if (canLuo(it)) sayLuo(it); else toast('🎙️ No Dholuo voice yet – helpers can record it'); },
  elSay() { sayAbc(cur().it); },
  type() {
    const ex = cur(), st = ex.st, i = $('tin'); if (!i) return;
    if (st.show) return exDone(false);
    const ok = norm(i.value) === norm(tText(ex.it)); beep(ok);
    if (ok) return exDone(st.miss === 0);
    st.miss++; if (st.miss >= 2) { st.show = true; render(); } else { i.classList.add('shake'); setTimeout(() => i.classList.remove('shake'), 500); }
  }
};
let sayMR = null;
function cancelSayRec() { const m = sayMR; sayMR = null; try { if (m && m.state === 'recording') m.stop(); } catch (e) {} }

