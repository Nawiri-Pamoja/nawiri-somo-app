/* ================= SCREENS ================= */
let view = 'who', ctx = {}, deferredInstall = null, learnOK = false;   // learnOK: the sum for the Learners page was solved (issue #66)
function go(v, c) { const lost = rec && rec.fromQueue && view === 'recorder';   // leaving the recorder with a clip (#177): dropped as before, but never without a word
  tipClose(); adultClose(); stopSound(); cancelRec(); cancelSayRec(); if (v === 'who') lockHelper(); view = v; ctx = c || {}; render(); window.scrollTo(0, 0); if (lost) toast('Recording not kept'); }
function lockHelper() { helper = false; QUICK = false; learnOK = false; }    // the device goes to another learner: helper mode ends (issue #49)
const VIEWS = {};
/* screens that are not "inside a profile": the main menu, making a profile and the adults' area (issues #51, #66) */
const NOKID = ['who', 'newp', 'gate', 'pin', 'helper', 'learners', 'legend', 'guide', 'check', 'recorder', 'rev', 'outbox', 'chkres', 'guest', 'guestbox'];
const todayN = p => p.last === dayN() ? (p.today || 0) : 0;          // lessons done today (☀️ goal: 3)
const sunDots = n => [0, 1, 2].map(i => `<i class="${n > i ? 'on' : ''}"></i>`).join('');
/* something to check for the super-helper: only a dot outside the helper area, the number only behind the sum/PIN (#147) */
const GDOT = '<b class="gbadge" role="img" aria-label="new things to check"></b>';
function render() {
  const p = P(), full = view === 'ses' || view === 'duel' || view === 'guest', kid = p && !full && !NOKID.includes(view), nb = S.sup && REVQ ? openItems().length : 0;
  document.body.className = full ? 'full' : '';
  /* header: left the logo (→ main menu) and, inside a profile, the child's animal; right 🌱 ☀️ (inside a profile) and ⚙ (→ adults' area) */
  $('hdr').className = kid ? 'kid' : '';
  $('hme').innerHTML = kid ? avH(p) : '';
  $('hstat').innerHTML = (kid ? `<span onclick="tip('seeds')">${Array.from(plantOf(p.seeds || 0)[1])[0]}${p.seeds || 0}</span><span class="hday" onclick="tip('day')">☀️${sunDots(todayN(p))}</span>` : '') +
    `<button class="hgear" onclick="adultOpen()" aria-expanded="false" aria-label="For adults: helpers, learners, what things mean${nb ? ' · new things to check' : ''}">${icon('settings', '⚙️')}${nb ? GDOT : ''}</button>`;
  adultMenuDraw();                                                    // the ⚙ menu, if open: dot and the active page
  const tab = {list: 'games', memory: 'games'}[view] || view;          // games inside "Play" keep the bottom bar
  $('nav').innerHTML = p && ['home', 'games', 'dict', 'me'].includes(tab) ? [['home', icon('path', '🛤️'), 'Path', 'Yo'], ['games', icon('games', '🎲'), 'Play', 'Tugo'], ['dict', icon('words', '📖'), 'Words', 'Weche'], ['me', avH(p), 'Me', 'An']]
    .map(n => `<button class="${tab === n[0] ? 'on' : ''}" onclick="navTap('${n[0]}')"><span>${n[1]}</span>${TT(n[2], n[3])}</button>`).join('') : '';
  $('nav').style.display = $('nav').innerHTML ? 'flex' : 'none';
  (VIEWS[view] || VIEWS.who)($('app'));
  if (SAVEFAIL && FULLW[view]) $('app').insertAdjacentHTML('afterbegin', `<p class="note fullw" role="status"><b>⚠ This phone is full: ${FULLW[view]} may not be saved. Make some space.</b></p>`);
}
/* the last save failed (#154): one line at the top of the adults' pages only – never on a child's screen, no sound */
const FULLW = {learners: 'progress', helper: 'your texts', recorder: 'your texts'};
VIEWS.ses = app => sesView(app);

/* ---------- who is learning? ---------- */
const AVS = ['🦁', '🐘', '🦛', '🐊', '🐒', '🐇', '🐢', '🦒', '🦓', '🐟', '🐦', '🐝', '🐸', '🦆', '🐐', '🐄', '🐆', '🦏', '🐑', '🐓', '🦋', '🐌', '🦎', '🐞'];
/* when every animal is taken, a child gets an animal again with a coloured ring (p.ring = 1, 2, …; issue #35).
   Colours from design/tokens.json: brand-blue, brand-orange, clay, ink. Profiles without p.ring look as before. */
const RINGS = ['#1c75b8', '#f89c36', '#b5462a', '#2b2a26'];
const avH = p => p.ring ? `<i class="ring" style="--rc:${RINGS[(Math.max(1, p.ring | 0) - 1) % RINGS.length]}">${emo(p.av)}</i>` : emo(p.av);   // the animal as a picture file (#59)
/* the animals a child can pick: the free ones; when none is free, every animal with the first ring no one has (never empty) */
function freeAvs(except) {
  const others = S.profiles.filter(q => q !== except), used = (a, r) => others.some(q => q.av === a && (q.ring || 0) === r);
  const free = AVS.filter(a => !used(a, 0)).map(a => ({av: a, ring: 0}));
  return free.length ? free : AVS.map(a => { let r = 1; while (used(a, r)) r++; return {av: a, ring: r}; });
}
VIEWS.who = app => {
  const sum = S.profiles.reduce((a, p) => a + (p.seeds || 0), 0), trees = Math.min(12, Math.floor(sum / 150));
  app.innerHTML = `<img class="logo-lg" src="${LOGO}" alt=""><h2 class="c">Nawiri Pamoja</h2>
    <div class="avs">${S.profiles.map(p => `<button class="av" onclick="pickP('${p.id}')"><span>${avH(p)}</span>${p.name ? `<b class="avn">${esc(p.name)}</b>` : ''}<small>${plantOf(p.seeds || 0)[1]} ${p.seeds || 0}</small></button>`).join('')}
      <button class="av new" onclick="go('newp',{step:1})"><span>+</span></button></div>
    ${S.profiles.length ? `<div class="village"><b>Pamoja</b> · ${'🌳'.repeat(trees) || '🌱'} · ${sum}</div>` : ''}
    ${offCan() ? `<p id="offs" class="offs">${offH()}</p>` : ''}`;          // adults: ⚙ in the header; ready offline (#150)
};
function pickP(id) { lockHelper(); S.cur = id; save(); go('home'); }
/* a new profile: 1 the animal, 2 the name (optional since #313: ▶ goes on with an empty field too, so a child alone who
   cannot write yet is not stopped; the field is not focused by itself, so the keyboard does not cover ▶), 3 the way in.
   🔊 on the animal and name steps plays the spoken instruction of the step (issue #135): the Dholuo recording, then the
   English (recording or device voice); shown only when one of them can be played.
   Each step also plays its line once by itself when it appears (#22): only the Dholuo recording (the child's language is not
   known yet, so never the device voice), else silent; once per step and visit (ctx.said), not again on a re-render; a tap
   stops it (insPlay). The way-in step has no line of its own: it plays only the marked card's line (#214; on arrival
   🐣 ins_way_new), so a child who cannot read hears the sentence of the card that is marked.
   Way in (#22): a tap on a card plays its line (Dholuo recording, then English) and marks it; 🐣 Achako is marked first;
   ▶ makes the profile with the marked way (mkP). The Learners page shows the same icon and name (WAYS below). */
const insStartBtn = k => { const it = I('ins_' + k); if (!insCan(it, 'luo') && !insCan(it, 'en')) return '';
  return `<button class="spk insb" onclick="insStart(event,'${k}')" aria-label="Listen">🔊</button>`; };
function insStart(e, k) { if (e) e.stopPropagation(); stopSound(); insPlay([[I('ins_' + k), ['luo', 'en']]]); }
function insAuto(step, ks) { const s = ctx.said = ctx.said || {}; if (s[step]) return; s[step] = 1; insPlay(ks.map(k => [I('ins_' + k), ['luo']])); }
const WAY_CARDS = [['way_new', '🐣', 'Achako', 'I am new. Listen, then learn to read.', 'en', 'A'],
  ['way_read', '📖', 'Anyalo somo', 'I can read. Start with words.', 'en', 'C'],
  ['way_luo', '🔁', 'I speak English', 'I want to learn Dholuo.', 'luo', 'C']];
/* a quick second tap on ▶ of the name step lands on a card of the way-in step: ▶ of the name step lies where the second
   card is (measured at six sizes, also 800×1280), so the mark moved from 🐣 to 📖 and the next ▶ made a profile that
   starts at stage C, which cannot be changed afterwards. Since the name is optional (#313) every child who does not write
   passes this ▶. So the three cards take no tap for WAY_WAIT after the step appears (as CH_WAIT and LIT_WAIT); ▶ is
   not delayed. d < 0: the device's clock was set back since: let the tap through, as navTap() does. */
const WAY_WAIT = 800; let wayAt = 0;
function wayTap(i) { const d = Date.now() - wayAt; if (d >= 0 && d < WAY_WAIT) return; ctx.way = i; document.querySelectorAll('.starts button').forEach((b, j) => { b.classList.toggle('on', j === i); b.setAttribute('aria-pressed', j === i); });
  stopSound(); insPlay([[I('ins_' + WAY_CARDS[i][0]), ['luo', 'en']]]); }
function wayGo() { const w = WAY_CARDS[ctx.way || 0]; mkP(w[4], w[5]); }
VIEWS.newp = app => {
  if (ctx.step === 1) { app.innerHTML = `<h2 class="c">${tone('👋')} ${insStartBtn('animal')}</h2><div class="avs">${freeAvs().map(c => `<button class="av" onclick="ctx.av='${c.av}';ctx.ring=${c.ring};ctx.step=2;render()"><span>${avH(c)}</span></button>`).join('')}</div>
    <button class="small-link" onclick="go('who')">‹</button>`; insAuto(1, ['animal']); return; }
  if (ctx.step !== 3) { ctx.step = 2;
    app.innerHTML = `<h2 class="c"><span style="font-size:64px">${avH(ctx)}</span> ${insStartBtn('name')}</h2>
    <input id="pname" maxlength="16" placeholder="${NAME_PH}" autocomplete="off" value="${esc(ctx.name || '')}" oninput="ctx.name=this.value" onkeydown="if(event.key==='Enter')nameNext()">
    ${nextBtn('nameNext()').replace('aria-label="Next"', 'aria-label="Continue"')}
    <button class="small-link" onclick="ctx.step=1;render()">‹</button>`;
    insAuto(2, ['name']); return; }
  const w = ctx.way || 0, nm = (ctx.name || '').trim();
  // animal and name on one line, so the three cards and ▶ fit a small screen without scrolling (360×560, 320×568); no name: only the animal
  app.innerHTML = `<h2 class="c wayh"><span>${avH(ctx)}</span>${nm ? `<small class="pnm">${esc(nm)}</small>` : ''}</h2>
    <div class="starts">${WAY_CARDS.map((c, i) => `<button class="${i === w ? 'on' : ''}" aria-pressed="${i === w}" onclick="wayTap(${i})"><span>${c[1]}</span><b>${c[2]}</b><small>${c[3]}</small></button>`).join('')}</div>
    ${nextBtn('wayGo()').replace('aria-label="Next"', 'aria-label="Continue"')}
    <button class="small-link" onclick="ctx.step=2;render()">‹</button>`;
  insAuto(3, [WAY_CARDS[w][0]]);   // #214: only the marked card's line (on arrival 🐣), so what is heard belongs to it
};
/* the name is optional (#313, replaces the required name of #132: every animal exists only once on a device, #35, so
   adults tell profiles apart without it). ▶ and Enter go on, also with an empty or blank field; mkP() trims it. */
const NAME_PH = 'Nyingi / name (not needed)';
function nameNext() { ctx.step = 3; wayAt = Date.now(); render(); }
/* one profile = one learning path: dir and start are set here only and never change (issue #21).
   A wrong pick → delete the profile in the helper area (🗑) and make a new one. */
function mkP(d, start) {
  const p = {id: 'p' + Date.now().toString(36), av: ctx.av, name: (ctx.name || '').trim().slice(0, 16), dir: d, start, seeds: 0, stars: {}, prog: {}};
  if (ctx.ring) p.ring = ctx.ring;
  S.profiles.push(p); S.cur = p.id; save(); keepStorage(); go('home');     // keepStorage(): also devices only children use (#154)
}

/* ---------- the path ---------- */
function ownUnit() { const ids = TOPICS.own.ids; return ids.length ? {id: 'H_own', stage: 'H', kind: 'W', e: '⭐', en: 'Our own words', luo: 'Wechewa', ids, idx: -1} : null; }
/* A stage is open when its first lesson is open for this child (#133): "all lessons open", gated lessons and the later
   ways in work as for lessons. Stage H is open with "Our own words". A stage before the child's start is optional (B2 for Anyalo somo). */
const stageOpen = (p, id) => (id === 'H' && !!ownUnit()) || (firstIdx(id) >= 0 && unlocked(p, PATH[firstIdx(id)]));
const stageOpt = (p, id) => id !== 'H' && firstIdx(id) < firstIdx(p.start || 'A');
/* stage B (#201, #218): the 27 letters, learnt = lesson passed; with one learnt the row is a button to litSheet (big, a tap says it) */
const litCells = b => LIT_SEQ.map((l, i) => { const ok = passed(P(), PATH.find(u => u.kind === 'LT' && u.l === l));
  return b && ok ? `<button class="lc ok" aria-label="${esc(l)}" onclick="litSay(${i})">${H(l)}</button>` : `<span class="lc${ok ? ' ok' : ''}">${H(l)}</span>`; }).join('');
const litRow = () => { const c = litCells(), a = 'aria-label="Letters learnt"'; return c.includes(' ok') ? `<button class="lrow tap" ${a} onclick="litSheet()">${c}</button>` : `<div class="lrow" role="img" ${a}>${c}</div>`; };
function litSheet() { sheet(`<div class="lrow lbig">${litCells(1)}</div>`, [[icon('close', '✕'), 'closeModal()', 'alt']]); const m = $('modal'); m.classList.add('lsh'); m.onclick = e => e.target === m && closeModal(); }   // lsh: ✕ stays at the sheet's lower edge (27 letters are higher than a 320 px wide window); closeModal() → litShut()
/* #303: ✕ lies over the bottom bar (it reaches over all four tabs; its middle is at the left edge of “Words”): the first
   tap closes the sheet at once, a quick second tap opened the word list. For LIT_WAIT after the sheet closed (✕, a tap outside, the back key) the bar takes no tap, the
   time the app already waits against a quick second tap (CH_WAIT, #31). Only the bar; without the sheet nothing waits. */
const LIT_WAIT = 800; let litAt = 0;
function navTap(v) { const d = Date.now() - litAt; if (d >= 0 && d < LIT_WAIT) return; go(v); }   // d < 0: the device's clock was set back since the sheet closed (litAt lives as long as the page): the bar must not stay dead
function litSay(i) { const it = lsound(LIT_SEQ[i]); stopSound(); if (canLuo(it)) sayLuo(it); }
/* #283: the sheet closed (✕, a tap outside, the back key): the next lesson back into view if it is not completely inside
   the window (under the header, above the bottom bar), as at the end of the pause. Not after a stage tile or #247 (ctx.stage).
   A moment later: after the back key the browser puts back the scroll position of the history entry, which stops a scroll begun at once. */
function litShut() { setTimeout(() => { const n = $('nownode'); if (n && view === 'home' && !ctx.stage && !$('modal') && !homeSeen(n)) homeGo(n); }); }
const homeSeen = n => { const r = n.getBoundingClientRect(); return r.top >= Math.max(0, $('hdr').getBoundingClientRect().bottom) - 1 && r.bottom <= innerHeight - $('nav').offsetHeight + 1; };
const homeGo = n => n.scrollIntoView({block: 'center', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'});
/* what a tap in the pause stops it on (#283): something that can be tapped; a tap on the heading or empty space does not */
const HOME_TAPS = 'button, a, input, select, textarea, label, [onclick], [role="button"]';
/* #218: the row 1.5 s first if it does not fit with the next lesson; a swipe, a wheel or a tap on something that can be
   tapped stops it (#283). Once per opening of the path (ctx.hs): the screen is drawn again 0.8 s after the app starts and
   when another copy of the app saved, and that must neither put the page back to the top nor start a new pause; so the
   node is looked up when the pause ends. A page no longer at the top (a swipe) keeps its place. */
let homeWait = null;
function homeScroll(n) {
  if (!$('app').querySelector('.lrow') || n.getBoundingClientRect().bottom + scrollY <= innerHeight - $('nav').offsetHeight) return setTimeout(() => n.scrollIntoView({block: 'center'}), 50);
  if (ctx.hs) return; ctx.hs = 1;
  if (homeWait) homeWait();
  scrollTo(0, 0);
  // pointercancel: the browser took the touch for a swipe
  const E = ['pointerdown', 'pointercancel', 'wheel'], stop = e => { if (e && e.type === 'pointerdown' && !(e.target.closest && e.target.closest(HOME_TAPS))) return;
      clearTimeout(t); E.forEach(x => removeEventListener(x, stop, true)); homeWait = null; },
    t = setTimeout(() => { stop(); const m = $('nownode'); if (m && view === 'home' && scrollY < 3) homeGo(m); }, 1500);
  E.forEach(e => addEventListener(e, stop, {capture: true, passive: true})); homeWait = stop;
}
VIEWS.home = app => {
  const p = P(); if (!p) return go('who');
  const fr = frontier(p), sts = stagesFor(p), stage = ctx.stage || PATH[fr].stage, st = sts.find(s => s.id === stage) || sts[0];
  let units = PATH.filter(u => u.stage === st.id); const own = st.id === 'H' && ownUnit(); if (own) units = [own].concat(units);
  const due = reviewDue(p).length;          // only what this child can solve (#20); ☀️ (today's goal) is in the header
  app.innerHTML = `<div class="stages">${sts.map(s => { const us = PATH.filter(u => u.stage === s.id), d = us.filter(u => p.stars[u.id]).length;
      const on = s.id === st.id, open = on || stageOpen(p, s.id);          // the current stage is always open
      return `<button data-st="${s.id}" class="${on ? 'on' : ''}${open ? '' : ' lock'}" ${open ? `onclick="go('home',{stage:'${s.id}'})"` : 'disabled'}><span>${s.e}</span><small>${d}/${us.length}</small>${stageOpt(p, s.id) ? '<small class="stopt">optional</small>' : ''}${open ? '' : '<i class="lk">🔒</i>'}</button>`; }).join('')}</div>
    <div class="sthead"><h2>${st.e} ${TT(st.en, st.luo)}</h2>
      ${due ? `<div class="day"><button class="due" onclick="startReview()">🔁 ${due}<small>to review</small></button></div>` : ''}</div>
    ${st.id === 'B' ? litRow(p) : ''}
    <div class="path">${units.map((u, n) => { const open = u.idx < 0 || unlocked(p, u), s = p.stars[u.id] || 0, now = u.idx === fr;
      const ok = u.idx < 0 ? s > 0 : passed(p, u);
      return `<button class="node z${n % 4} ${open ? '' : 'lock'} ${ok ? 'done' : s ? 'again' : ''} ${now ? 'now' : ''}" ${open ? `onclick="openUnit('${u.id}')"` : 'disabled'} ${u.id === ctx.at ? 'id="atnode"' : now ? 'id="nownode"' : ''}>
        <span class="ne ${/^[A-Za-z'0-9]+$/.test(u.e) ? 'txt' : ''}">${open ? esc(u.e) : '🔒'}</span><span class="nl">${TT(u.en, u.luo)}</span><span class="ns">${'⭐'.repeat(s)}${'☆'.repeat(3 - s)}</span></button>`; }).join('')}</div>`;
  const n = $('nownode'); if (n && !ctx.stage) homeScroll(n);
  /* back from a lesson that was not the next one (#247): its node in view at once (no #218 pause); once per opening, a redraw keeps the page */
  if ($('atnode') && !ctx.atd) { ctx.atd = 1; setTimeout(() => { const a = $('atnode'); if (a && view === 'home') a.scrollIntoView({block: 'center'}); }); }
};
function openUnit(id, k) {          // k: opened from the list of dialogues/stories in "Play" (✕ goes back there)
  const u = id === 'H_own' ? ownUnit() : PATH.find(x => x.id === id); if (!u) return;
  if (u.kind === 'D') return go('dlg', {u, n: 1, k}); if (u.kind === 'ST') return go('story', {u, tr: false, k});
  startSession(u, sessionFor(u), !k);
}
function startReview() { const p = P(), q = reviewSession(p); startSession({id: null, en: 'Review'}, q); }
/* Result screen. Not passed yet (B/B2, `again`, #163): ↻ pulses, below it the path pill – no ✕ (a big ✕ under the stars
   reads as “wrong”). #163 also keeps ▶ (in the `again` case ↻) on a small screen without scrolling (360×616, 320×568):
   ↻ and ▶ side by side from 320 px (`.rbtn`), 📖 🎉 and ☀️ 🎉 3/3 share one row above the stars when both show (`.two`),
   “+N 🌱” and “💧 +N 🌱” share a line, and so do the (smaller) plant and the seed count. */
VIEWS.res = app => {
  const r = ses.res, p = P(), pl = plantOf(p.seeds), u = ses.u && ses.u.id && PATH.find(x => x.id === ses.u.id), again = u && gated(u) && !passed(p, u);
  const redo = `${ses.u && ses.u.id ? `openUnit('${ses.u.id}')` : 'startReview()'}`;
  const nx = u && !again && PATH[u.idx + 1], more = nx && unlocked(p, nx);      // ▶ = go on: the next lesson, as in every exercise
  const two = r.firstBook && r.goal, pill = `<button class="topath" onclick="toPath()"><span>${icon('path', '🛤️')}</span>${TT('Path', 'Yo')}</button>`;
  const sun = r.goal ? '<div class="sungoal"><span class="sun">☀️</span><span>🎉 3/3</span></div>' : '';
  app.innerHTML = `<div class="card res${two ? ' two' : ''}">${r.firstBook ? '<div class="bookgoal" role="img" aria-label="Your first little book!"><span class="bk">📖</span><span>🎉</span></div>' : ''}${two ? sun : ''}<div class="stars">${'⭐'.repeat(r.stars)}<span class="off">${'⭐'.repeat(3 - r.stars)}</span></div>
    ${two ? '' : sun}
    <div class="tt">${again ? 'Tem kendo! ' + tone('💪') : dir() === 'en' ? 'Ber ahinya!' : 'Well done!'}</div>${again ? '<div class="nt">Once more – you are getting it!</div>' : ''}<div class="gain">+${r.gain} 🌱${r.kept ? ` <span class="kept" onclick="tip('kept')">💧 +${r.kept} 🌱</span>` : ''}</div>
    <div class="seeds"><span class="plant">${pl[1]}</span> <span class="nt">${p.seeds} 🌱</span></div></div>
    ${again ? `<div class="row2"><button class="go pulse" onclick="${redo}">${icon('again', '↻')}</button></div>${pill}`
      : `<div class="row2 rbtn"><button class="go alt" onclick="${redo}">${icon('again', '↻')}</button><button class="go" onclick="${more ? `openUnit('${nx.id}')` : 'toPath()'}">${icon('next', '▶')}</button></div>
        ${more ? pill : ''}`}`;
  /* one spoken line once per result, in the home language (dir 'en': only the Dholuo recording; none → silent; a tap
     stops it): the first booklet (#162) its own line, not passed yet “try once more”, otherwise “well done” (#29);
     the path English → Dholuo (dir 'luo') speaks no line by itself (#302) */
  if (!r.said && dir() === 'en') { r.said = 1; insPlay([[I(r.firstBook ? 'ins_book_done' : again ? 'ins_try_again' : 'ins_well_done'), insHome()]]); }
};

/* ---------- dialogue + story ---------- */
const xBack = () => `<button class="x xtop" onclick="dlgBack()" aria-label="Back">${icon('close', '✕')}</button>`;     // as in lessons
function dlgBack() { if (ctx.k) return go('list', {k: ctx.k}); const b = pathAt(ctx.u); go('home', b || undefined); }   // from the path: as a lesson's ✕ (#247)
VIEWS.dlg = app => {
  const u = ctx.u, its = u.ids.map(I), n = Math.min(ctx.n, its.length);
  app.innerHTML = `${xBack()}<h2>${emo(u.e)} ${TT(u.en, u.luo)}</h2><div class="chat">${its.slice(0, n).map(it => `<div class="b ${it.who === 'a' ? 'app' : 'me'}" onclick="sayT(I('${it.id}'))"><div class="bt"><span class="tt2">${esc(tText(it))}</span><span class="nt2">${esc(nText(it))}</span></div><span>🔊</span></div>`).join('')}</div>
    ${n < its.length ? nextBtn('ctx.n++;render()') : nextBtn(`startSession(ctx.u,sessionFor(ctx.u),!ctx.k)`, '✓ ' + icon('next', '▶'))}`;
  sayT(its[n - 1]); window.scrollTo(0, document.body.scrollHeight);
};
VIEWS.story = app => {
  const u = ctx.u, its = u.ids.map(I);
  app.innerHTML = `${xBack()}<h2>${emo(u.e)} ${TT(u.en, u.luo)}</h2><div class="chips"><button class="chip ${ctx.tr ? 'on' : ''}" onclick="ctx.tr=!ctx.tr;render()">👁 ${dir() === 'en' ? 'Dholuo' : 'English'}</button></div>
    <div class="story">${its.map(it => `<button onclick="sayT(I('${it.id}'))"><span class="tt2">${esc(tText(it))}</span>${ctx.tr ? `<span class="nt2">${esc(nText(it))}</span>` : ''}</button>`).join('')}</div>
    ${nextBtn(`startSession(ctx.u,sessionFor(ctx.u),!ctx.k)`, '❓ ' + icon('next', '▶'))}`;
};

/* ---------- games ----------
   Level-aware (issue #23), with the same rule as the review 🔁 (issue #20, canDo in app_session.js):
   'hear' – before the child reads Dholuo: pictures and sound only (memory picture ↔ picture, two players hear → tap the picture, in turns);
   'read' – Dholuo text only for words made of letters whose lesson it passed (memory picture ↔ Dholuo word, two players read → tap the picture);
   'en'   – English text from stage C on (B2 passed or started at C), and always for learners of Dholuo: as before.
   Only words the child has met (seen in a lesson or due in reviews, p.prog); fewer than GAME_MIN → the tile shows 🔒.
   Look-alike pictures (#116): never two of one group on a memory board (so the board counts only words apart(), `ok`)
   or among the choices of two players (options()). */
const GAME_MIN = 4;
function gameSetup(p, game) {
  const can = canDo(p), uniq = f => (it, i, a) => a.findIndex(x => f(x) === f(it)) === i;
  const met = Object.keys(p.prog).map(I).filter(it => it && it.kind === 'w' && luoOf(it) && it.en.length < 16);
  const g = (lv, pool) => ({lv, pool, ok: (game === 'memory' ? apart(pool) : pool).length >= GAME_MIN});
  if (can.en) return g('en', met);
  const read = can.rd.length >= 3 ? met.filter(it => kidPic(it, can.sh) && decodable(it, can.K)).filter(uniq(luoOf)).filter(uniq(it => it.pic)) : [];
  if (g('read', read).ok) return g('read', read);
  return g('hear', met.filter(it => it.picOk && (game !== 'duel' || canT(it))).filter(uniq(it => it.pic)));   // the duel is played by ear: only words with a voice
}
/* Dialogues, stories and typing open when their course stage is reached (🔒 before: children see there is more to come) */
const stageReached = (p, k) => { const u = PATH.find(x => x.kind === k); return !!u && (S.set.openAll || frontier(p) >= firstIdx(u.stage)); };
const gameLock = () => `<div class="card"><div class="pic xl">🔒</div><button class="go alt" onclick="go('games')">${icon('close', '✕')}</button></div>`;
VIEWS.games = app => {
  const p = P(), due = reviewDue(p).length;
  const tile = (g, on, act, e, en, luo, sm) => `<button class="tile ${on ? '' : 'off'}" data-g="${g}" ${on ? `onclick="${act}"` : 'disabled'}><span class="e">${on || g === 'rev' ? e : '🔒'}</span>${TT(en, luo)}<small>${sm || ''}</small></button>`;
  app.innerHTML = `<div class="grid">
    ${tile('rev', due, 'startReview()', '🔁', 'Review', 'Nwo', due)}
    ${tile('memory', gameSetup(p, 'memory').ok, "go('memory',{})", '🧩', 'Memory', 'Par')}
    ${tile('duel', gameSetup(p, 'duel').ok, "go('duel',{})", '🤝', 'Two players', 'Ji ariyo')}
    ${tile('D', stageReached(p, 'D'), "go('list',{k:'D'})", '💬', 'Dialogues', 'Wuoyo')}
    ${tile('ST', stageReached(p, 'ST'), "go('list',{k:'ST'})", '📚', 'Stories', 'Sigendini')}
    ${tile('T', stageReached(p, 'T'), "go('list',{k:'T'})", '⌨️', 'Typing', 'Ndiko')}</div>`;
};
VIEWS.list = app => { app.innerHTML = `<div class="grid">${PATH.filter(u => u.kind === ctx.k).map(u => `<button class="tile" onclick="openUnit('${u.id}','${ctx.k}')"><span class="e">${u.e}</span>${TT(u.en, u.luo)}<small>${'⭐'.repeat(P().stars[u.id] || 0)}</small></button>`).join('')}</div>`; };
VIEWS.memory = app => {
  if (!ctx.cards) { const g = gameSetup(P(), 'memory'); if (!g.ok) { app.innerHTML = gameLock(); return; }
    const cards = []; ctx.lv = g.lv; apart(shuffle(g.pool), 6).forEach(w => { cards.push({id: w.id, t: 'a', w}); cards.push({id: w.id, t: 'b', w}); }); ctx.cards = shuffle(cards); ctx.up = []; ctx.matched = new Set(); ctx.moves = 0; }
  const won = ctx.matched.size === ctx.cards.length / 2, lv = ctx.lv;
  const face = c => lv === 'hear' || (lv === 'read' && c.t === 'a') ? `<span class="mce">${emo(c.w.pic, c.w)}</span>`      // stage A: picture ↔ the same picture
    : lv === 'read' ? mct(luoOf(c.w)) : c.t === 'a' ? `<span class="mce">${emo(c.w.pic, c.w)}</span>${mct(luoOf(c.w))}` : mct(c.w.en);
  app.innerHTML = `<div class="mem ${lv}">${ctx.cards.map((c, i) => { const m = ctx.matched.has(c.id), up = m || ctx.up.includes(i);
    return up ? `<div class="mc up ${m ? 'done' : ''}">${face(c)}</div>` : `<button class="mc" onclick="flip(${i})">?</button>`; }).join('')}</div>
    ${won ? `<div class="card mwon"><div class="pic">🎉</div><div class="row2 rbtn"><button class="go alt" onclick="memGo('memory')">${icon('again', '↻')}</button><button class="go" onclick="memGo('games')">${icon('next', '▶')}</button></div></div>` : ''}`;
  memFit();
};
/* a word on a card (#240): the columns of the board never widen (minmax(0,1fr) in app.css). A card whose word is wider than
   the card, or whose picture and word are higher than the card (a square), is fitted, step by step, only as far as needed:
   the word gets smaller, at most down to MEM_MIN px; a word still too wide may use the card's side padding (.wide), then it
   breaks inside the card: in its middle with a hyphen (memBreak(), so no letter stands alone), and anywhere if a half is
   still too wide (.brk); then the lines
   come closer (.tight) and, last, the picture gets smaller (not below 20 px). Cards that fit are not touched.
   Measured after each drawing of the board (each flip draws it again). */
const MEM_MIN = 14, mct = s => `<span class="mct">${esc(s)}</span>`;
function memFit() {
  const ts = [...document.querySelectorAll('#app .mc .mct')]; if (!ts.length) return;
  if (document.fonts && document.fonts.status !== 'loaded') document.fonts.ready.then(() => { if (view === 'memory') render(); });   // measured again with the school font
  const px = e => parseFloat(getComputedStyle(e).fontSize);
  ts.forEach(t => { const c = t.parentNode, cs = getComputedStyle(c); let w = c.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const wide = () => t.getBoundingClientRect().width > w + .5, high = () => c.offsetHeight > c.offsetWidth + .5, e = c.querySelector('.mce');
    let f = px(t), g = e ? px(e) : 0;
    while ((wide() || high()) && f > MEM_MIN) t.style.fontSize = (f = Math.max(MEM_MIN, f - 1)) + 'px';
    if (wide()) { c.classList.add('wide'); w = c.clientWidth; }
    if (wide()) memBreak(t, w);
    if (high()) c.classList.add('tight');
    while (e && high() && g > 20) e.style.fontSize = (g -= 2) + 'px'; });
}
function memBreak(t, w) {
  const s = t.textContent, out = s.split(' ').map(x => { t.textContent = x; if (t.getBoundingClientRect().width <= w + .5) return x;
    const a = Array.from(x), h = Math.ceil(a.length / 2); return a.slice(0, h).join('') + '\u00ad' + a.slice(h).join(''); });   // a soft hyphen
  t.textContent = out.join(' '); t.classList.add('brk');
}
/* the end of the game (#227): a low card (small 🎉, ↻ and ▶ side by side, .mwon) right under the board. Where board and card
   do not fit above the bottom bar together, the page moves the card above the bar once, after the last pair (the upper
   rows may leave the window); where they fit, nothing moves. */
function memEnd() { const c = document.querySelector('#app .mwon'), n = $('nav'); if (!c) return;
  const lim = n.offsetHeight ? n.getBoundingClientRect().top : innerHeight, d = c.getBoundingClientRect().bottom + 6 - lim;
  if (d > 0) scrollBy({top: d, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'}); }
/* ↻ and ▶ come to stand where the lowest row of cards just was, a moment after the tap on the last card (the card is low,
   or the page moved): a second tap, or a tap again because the card seemed slow, must not start a new game or leave
   before the child has seen 🎉 and heard the word. So both ignore taps for 0.8 s after the last pair (as "✓ Keep", #177). */
const MEM_WAIT = 800;
function memGo(v) { if (Date.now() - (ctx.wonAt || 0) < MEM_WAIT) return; if (v === 'memory') go('memory', {}); else go('games'); }
function flip(i) {
  if (ctx.up.length >= 2 || ctx.up.includes(i)) return; ctx.up.push(i); const me = ctx;
  if (ctx.up.length === 2) { ctx.moves++; const [a, b] = ctx.up.map(k => ctx.cards[k]), ok = a.id === b.id;
    if (ok) { ctx.matched.add(a.id); ctx.up = []; beep(true); if (ctx.lv === 'en') { ++spk; sayEn(a.w); } else sayBoth(a.w);      // before English text: Dholuo, then English
      if (ctx.matched.size === ctx.cards.length / 2) { const p = P(); p.seeds += SEEDS.game; save(); ctx.wonAt = Date.now(); render(); return memEnd(); } }
    else { beep(false); setTimeout(() => { if (ctx === me && view === 'memory') { ctx.up = []; render(); } }, 1100); } }
  render();
}
VIEWS.duel = app => {
  if (!ctx.pool) { const g = gameSetup(P(), 'duel'); ctx.lv = g.lv; ctx.pool = g.pool; ctx.score = [0, 0]; if (ctx.pool.length >= GAME_MIN) duelNext(); }
  if (ctx.pool.length < GAME_MIN) { app.innerHTML = `<div class="duel"><div class="dside flip"><div class="pic xl">🔒</div></div><div class="dmid"><button onclick="go('games')">${icon('close', '✕')}</button></div><div class="dside"><div class="pic xl">🔒</div></div></div>`; return; }
  const it = ctx.it, win = ctx.score.findIndex(s => s >= 5), pics = ctx.b === 'p';
  const q = ctx.lv === 'hear' ? `<button class="bigspk sm" onclick="sayT(ctx.it)">🔊</button>` : ctx.lv === 'read' ? `<b class="dw">${esc(luoOf(it))}</b>` : `${picH(it, 'md')}<b>${esc(nText(it))}</b>`;
  const side = k => { const wait = ctx.turn >= 0 && ctx.turn !== k;          // 'hear': the players take turns
    return `<div class="dside ${k ? 'flip' : ''}"><div class="dsc">${'⭐'.repeat(ctx.score[k])}</div>
    ${win >= 0 ? `<div class="pic xl">${win === k ? '🏆' : tone('👏')}</div>` : `<div class="dq">${q}</div>
    <div class="opts n4 ${pics ? 'pics' : ''}">${ctx.opts.map((o, i) => `<button class="opt ${ctx.lock[k] || wait ? 'dim' : ''} ${ctx.won !== null && o.id === it.id ? 'good' : ''}" ${wait ? 'disabled' : ''} onclick="duelTap(${k},${i})">${pics ? picH(o) : esc(tText(o))}</button>`).join('')}</div>`}</div>`; };
  app.innerHTML = `<div class="duel">${side(1)}<div class="dmid"><button onclick="go('games')">${icon('close', '✕')}</button>${win >= 0 ? `<button onclick="go('duel',{})">${icon('again', '↻')}</button>` : ''}</div>${side(0)}</div>`;
};
function duelNext() {
  const [a, b] = ctx.lv === 'hear' ? ['a', 'p'] : ctx.lv === 'read' ? ['la', 'p'] : ['n', 't'];
  const sh = ctx.lv === 'read' && sharedPics();   // read: more pictures only clear ones (#25)
  ctx.it = shuffle(ctx.pool.filter(x => x !== ctx.it))[0]; ctx.b = b; ctx.opts = options(ctx.it, a, b, ctx.pool, 4, sh && (x => kidPic(x, sh))); ctx.lock = [false, false]; ctx.won = null;
  ctx.turn = ctx.lv === 'hear' ? (ctx.turn === 0 ? 1 : 0) : -1;
  if (ctx.lv === 'hear') sayT(ctx.it);
}
function duelTap(k, i) {
  if (ctx.lock[k] || ctx.won !== null || ctx.score.some(s => s >= 5) || (ctx.turn >= 0 && k !== ctx.turn)) return; const me = ctx;
  if (val(ctx.opts[i], ctx.b) === val(ctx.it, ctx.b)) { ctx.won = k; ctx.score[k]++; beep(true); if (ctx.lv === 'read') sayBoth(ctx.it); else sayT(ctx.it);
    if (ctx.score[k] >= 5) { const p = P(); p.duels = (p.duels || 0) + 1; p.seeds += SEEDS.duel; save(); render(); return; } }
  else { ctx.lock[k] = true; beep(false); if (ctx.turn < 0 && (!ctx.lock[0] || !ctx.lock[1])) { render(); return; } ctx.won = -1; }
  render(); setTimeout(() => { if (ctx === me && view === 'duel') { duelNext(); render(); } }, 1300);
}

/* ---------- dictionary ---------- */
VIEWS.dict = app => {
  app.innerHTML = `${ctx.from === 'helper' ? `<button class="small-link back" onclick="go('helper')">‹ Helpers</button>` : ''}<input id="dq" placeholder="🔍 English / Dholuo" value="${esc(ctx.q || '')}" oninput="ctx.q=this.value;dictList()">
    <div class="chips scroll"><button class="chip ${!ctx.topic ? 'on' : ''}" onclick="ctx.topic='';render()">★</button>${Object.values(TOPICS).filter(t => t.ids.length && ['w', 'p', 's'].includes(t.kind)).map(t => `<button class="chip ${ctx.topic === t.code ? 'on' : ''}" onclick="ctx.topic='${t.code}';render()">${t.e} ${esc(t.en)}</button>`).join('')}</div><div id="dl"></div>`;
  dictList();
};
function dictList() {
  const q = apos(ctx.q || '').toLowerCase().trim(); let its = ctx.topic ? TOPICS[ctx.topic].ids.map(I) : KIND.w.concat(KIND.p, KIND.s).filter(it => !/^(d_|st_|tr_|bk_)/.test(it.id));
  if (q) its = its.filter(it => apos(it.en).toLowerCase().includes(q) || apos(luoOf(it)).toLowerCase().includes(q));   // both sides: a stored text may hold ’ (a helper's English, an old correction)
  const tot = its.length; its = its.slice(0, ctx.topic || q ? 120 : 40);
  $('dl').innerHTML = `<p class="note">${tot} ${tot > its.length ? '· type to search' : ''}</p>` + its.map(it => { const s = statusOf(it);
    return `<div class="dr"><span class="dp ${/^[0-9]{3,}$/.test(it.pic) ? 'dn' + it.pic.length : ''} ${/^[0-9]+$/.test(it.pic) ? 'dig' : ''}">${emo(it.pic, it)}</span><span class="dt"><b>${esc(it.en)}</b><i>${esc(luoOf(it) || '–')}${s === 'unsure' ? ' <u title="not checked">?</u>' : s !== 'base' ? ' ✓' : ''}</i></span>
      ${canEn(it) ? `<button class="spk sm" onclick="spk++;sayEn(I('${it.id}'))">🔊</button>` : ''}${canLuo(it) ? `<button class="spk sm luo-b" onclick="spk++;sayLuo(I('${it.id}'))">🔊</button>` : ''}${helper ? `<button class="spk sm" onclick="openEdit('${it.id}')">✎</button>` : ''}</div>`; }).join('');
}

/* ---------- me ---------- */
VIEWS.me = app => {
  const p = P(), pl = plantOf(p.seeds || 0), nx = PLANT.find(x => x[0] > (p.seeds || 0)), stars = Object.values(p.stars).reduce((a, b) => a + b, 0);
  app.innerHTML = `<div class="card"><div class="pic xl">${avH(p)}</div>${p.name ? `<div class="tt">${esc(p.name)}</div>` : ''}
    <div class="plant">${pl[1]}</div><div class="nt">${p.seeds || 0} 🌱${nx ? ` → ${nx[1]} ${nx[0]}` : ''}</div>
    <div class="stats">${[['stars', '⭐', stars], ['known', '📚', mastered(p)], ['lessons', '✅', Object.keys(p.stars).length]]
      .map(x => `<button onclick="tip('${x[0]}')">${x[1]}<b>${x[2]}</b></button>`).join('')}</div></div>
    <div class="badges">${badges(p).map((b, i) => `<button class="${b[2] ? 'on' : ''}" onclick="tip('b${i}')">${b[0]}</button>`).join('')}</div>`;      // only the child's own things (issue #51)
};
/* tap an icon → a small speech bubble that tells the child what it means.
   Dholuo lines are short and still need a check by a native speaker (marked ? on screen). */
function tipText(k, p) {
  const n = {stars: Object.values(p.stars).reduce((a, b) => a + b, 0), known: mastered(p), lessons: Object.keys(p.stars).length, seeds: p.seeds || 0}[k];
  const pl = plantOf(p.seeds || 0), nx = PLANT.find(x => x[0] > (p.seeds || 0));
  switch (k) {
    case 'stars': return ['⭐', n, `You collected ${n} stars in your lessons. One lesson gives up to 3 stars ⭐⭐⭐.`, `Iseyudo sulwe ${n}!`];
    case 'known': return ['📚', n, n ? `You already know ${n} words very well!` : `Words you know very well come here. Keep practising 🔁 and they will!`, `Ing'eyo weche ${n} maber!`];
    case 'lessons': return ['✅', n, `You finished ${n} lessons.`, `Isetieko puonj ${n}!`];
    case 'day': { const d = todayN(p); return ['☀️', `${Math.min(d, 3)}/3`, d >= 3 ? `You did 3 lessons today. The sun is up! ☀️` : `Today's goal: 3 lessons. You did ${d}.`, d >= 3 ? 'Iyude!' : 'Puonjri kawuono!']; }
    case 'seeds': return [pl[1], n, `Every lesson you finish gives you seeds 🌱. You have ${n}.${nx ? ` At ${nx[0]} your plant becomes ${nx[1]}!` : ''}`, `Ipidho kodhi ${n}!`];
    case 'kept': return ['💧', ses && ses.res ? '+' + ses.res.kept : '', `You got it right the second time. You kept going! 💧`, ''];      // English only (issue #63): no Dholuo line yet
  }
  const b = badges(p)[+k.slice(1)]; if (!b) return null;
  return [b[0], '', b[2] ? `You did it: ${b[1]}!` : `Not yet: ${b[1]}. You can do it!`, b[2] ? 'Iyude!' : 'Pok!'];
}
function tip(k) {
  const p = P(); if (!p) return; const t = tipText(k, p); if (!t) return;
  if (tip.k === k && $('tip')) return tipClose();
  tipClose(); tip.k = k;
  const d = document.createElement('div'); d.id = 'tip'; d.className = 'tip' + (/^b/.test(k) && !t[2].startsWith('You did') ? ' lockd' : ''); d.onclick = tipClose;
  d.innerHTML = `<span class="ti">${t[0]}${t[1] !== '' ? `<b>${t[1]}</b>` : ''}</span><span class="tx">${dir() === 'en' && t[3] ? `<i>${esc(t[3])} <u title="not checked">?</u></i>` : ''}${esc(t[2])}${t[4] ? `<small>${esc(t[4])}</small>` : ''}</span>`;
  document.body.appendChild(d);
}
function tipClose() { const d = $('tip'); if (d) d.remove(); tip.k = ''; }

/* ================= HELPERS (adults, native speakers) ================= */
/* ⚙ in the header (issue #51; three pages since #66; a side menu since #72) slides out a menu under the header:
   ✎ Helpers (the sum, or the PIN on a super-helper's device; turns helper mode on), 👥 Learners (the sum only, never the PIN),
   🌈 What things mean (no gate: children may look). ⚙ again, a tap outside it or back closes it; the page open is marked.
   Leaving the adults' area (back key, the gate's Back, the PIN's cancel, “Leave helper mode”) returns to where ⚙ was first
   tapped and ends helper mode (#55). Choosing another page in the menu ends helper mode and the Learners sum too, as before. */
let adultFrom = 'home';
const adultBack = () => go(adultFrom === 'home' && P() ? 'home' : 'who');
function adultLeave() { lockHelper(); adultBack(); }   // leaving the adults' area for a child's screen ends helper mode (button and back key)
const AREA = {helper: 'helper', pin: 'helper', recorder: 'helper', check: 'helper', guide: 'helper', rev: 'helper', outbox: 'helper', guestbox: 'helper', learners: 'learners', chkres: 'learners', legend: 'legend'};
function adultArea() { return view === 'gate' ? ctx.to : view === 'dict' ? (ctx.from === 'helper' ? 'helper' : '') : AREA[view] || ''; }
function adultOpen() {                                   // ⚙ opens the menu, or closes it when it is open
  if ($('amenu')) return adultClose();
  if (!NOKID.includes(view) && P()) adultFrom = 'home'; else if (['who', 'newp'].includes(view) || !P()) adultFrom = 'who';
  const d = document.createElement('div'); d.id = 'amenu'; d.onclick = e => { if (e.target === d) adultClose(); };   // a tap outside the menu closes it
  d.innerHTML = '<nav class="apanel" aria-label="For adults"></nav>'; document.body.appendChild(d); adultMenuDraw();
}
function adultClose() { const d = $('amenu'), g = document.querySelector('.hgear'); if (d) d.remove(); if (g) { g.classList.remove('on'); g.setAttribute('aria-expanded', 'false'); } }
function adultMenuDraw() {
  const d = $('amenu'), g = document.querySelector('.hgear'); if (!d) return;
  const nb = S.sup && REVQ ? openItems().length : 0, a = adultArea();
  d.style.top = Math.max(0, $('hdr').getBoundingClientRect().bottom) + 'px';      // under the header, so ⚙ stays there to close it
  d.firstChild.innerHTML = [['helper', '✎', 'Helpers', nb ? GDOT : ''], ['learners', tone('👥'), 'Learners', ''], ['legend', '🌈', 'What things mean', '']]
    .map(x => `<button class="aitem${a === x[0] ? ' on' : ''}"${a === x[0] ? ' aria-current="page"' : ''} onclick="adultPick('${x[0]}')"><span class="e">${x[1]}</span><span class="al">${x[2]}</span>${x[3]}</button>`).join('');
  if (g) { g.classList.add('on'); g.setAttribute('aria-expanded', 'true'); }
}
function adultPick(k) {
  const a = adultArea(); adultClose();
  if (k === a && view === k) return;                     // that page is already open
  if (k !== a) lockHelper();                             // another page: helper mode and the Learners sum end (#55, #66)
  if (k === 'helper') helperGate(); else if (k === 'learners') learnersGate(); else go('legend');
}
const sumGate = to => ({a: 6 + Math.floor(Math.random() * 4), b: 6 + Math.floor(Math.random() * 4), to});
function helperGate() { if (helper) return go('helper'); if (S.sup && S.sup.pin) return go('pin', {mode: 'open'}); go('gate', sumGate('helper')); }
function learnersGate() { if (helper || learnOK) return go('learners'); go('gate', sumGate('learners')); }
VIEWS.gate = app => { app.innerHTML = `<div class="card"><p class="note">${ctx.to === 'learners' ? 'For adults' : 'For helpers'}. Type the answer:</p><div class="tt">${ctx.a} × ${ctx.b} = ?</div>
  <input id="gin" inputmode="numeric" class="tin" onkeydown="if(event.key==='Enter')gateTry()"><div class="row2"><button class="btn alt" onclick="adultLeave()">Back</button><button class="btn" onclick="gateTry()">OK</button></div></div>`; };
function gateTry() {
  if (+$('gin').value !== ctx.a * ctx.b) { toast('✗'); return; }
  if (ctx.to === 'learners') { learnOK = true; return go('learners'); }
  if (S.sup && !S.sup.pin) { NEWSUP = S.sup; return go('pin', {mode: 'new'}); }      // super-helper device from before PINs existed
  if (S.pendingKey) return setKey(S.pendingKey);                                      // key link was opened without internet
  helper = true; go('helper');
}
const checkable = () => KIND.w.concat(KIND.p, KIND.s).filter(it => it.luo || S.edits[it.id]);
/* what a child hears on this device: English voice found? How much of stage A (listening) has a recording? */
const stageAWords = () => [...new Set([].concat(...PATH.filter(u => u.stage === 'A').map(u => u.ids)))].map(I).filter(it => it && it.pic);   // also the first entries of the guest door (#314)
function voiceInfo() {
  const ids = stageAWords(), n = ids.length, en = ids.filter(it => hasAudio(it.id, 'en')).length, luo = ids.filter(it => hasAudio(it.id, 'luo')).length;
  return `<p class="note voiceinfo">🔊 English voice on this device: <b>${V.en ? esc(V.en.name) : '⚠ none'}</b>${V.en ? '' : ' – only recorded English can be heard here'}. Stage A (listen), ${n} words: <b>${en}</b> with English recording, <b>${luo}</b> with Dholuo recording. Words without a voice are skipped in stage A.</p>`;
}
/* The Helpers page (#312, decided by Philipp, 12 Dec 2026): what a helper does every day first, everything rare under
   “More ⋯” (ctx.more: a later render() keeps it open, a fresh visit starts closed; go('helper', {more: 1}) opens it at once).
   The storage warning stays on the main part; a fresh answer to a note puts a dot on “More ⋯” until it is opened (ctx.ndot). */
const NDOT = '<b class="gbadge" role="img" aria-label="new answers to your notes"></b>';
function helperMoreTap() { ctx.more = !ctx.more; ctx.ndot = 0; render(); }
function helperFiles() {
  return `<p class="note">${CONFIG.sendUrl ? 'No internet for a long time? Save a file and send it by WhatsApp or e-mail, or bring it to another device with “Import”.' : 'Save one file with everything new and send it by WhatsApp or e-mail to Nawiri Pamoja, or open it on another device with “Import”.'}</p>
   <div class="hl"><button class="btn ${CONFIG.sendUrl ? 'alt' : ''}" onclick="exportAll(false)">💾 Save as a file</button><label class="btn alt">📥 Import<input type="file" hidden onchange="importAny(this.files[0])"></label></div>${S.lastFile ? `<p class="note lastfile">💾 Last file: ${new Date(S.lastFile).toLocaleString()}</p>` : ''}
   <p class="note"><button class="chip" onclick="exportAll(true)">📦 Everything again as a file</button> (only if a file got lost)</p>`;
}
function helperMoreH() {                                   // under “More ⋯”: only drawn when open
  const all = checkable(), chk = all.filter(it => S.edits[it.id] || it.chk).length, uns = all.filter(it => statusOf(it) === 'unsure').length, rec = all.concat(KIND.syl).filter(it => hasAudio(it.id, 'luo')).length;
  const tg = (k, lab) => `<button class="chip ${S.set[k] ? 'on' : ''}" onclick="S.set.${k}=!S.set.${k};save();render()">${S.set[k] ? '☑' : '☐'} ${lab}</button>`;
  return `<div class="hmorep">${notesList()}
   ${CONFIG.feedbackMail ? `<p class="note">Pictures or something longer?<br>E-mail <a href="mailto:${esc(CONFIG.feedbackMail)}?subject=Somo">${esc(CONFIG.feedbackMail)}</a></p>` : ''}
   ${CONFIG.sendUrl ? `<h3>Files</h3>${helperFiles()}` : ''}
   <h3>Super-helpers</h3>
   ${S.sup ? `<p class="note">⭐ <b>${esc(S.sup.name)}</b> – super-helper for ${S.sup.langs.map(langName).join(' and ')}.<br>You check what others send.${REVQ === null ? ' Connect to the internet to see it.' : ''}</p>
     <div class="hl"><button class="btn ${openItems().length ? '' : 'alt'}" onclick="go('rev',{})">🔔 ${openItems().length} to check</button><button class="chip" onclick="dropKey()">Remove key from this device</button></div>`
   : `<p class="note">One or two trusted native speakers check everything others send before children see it. They get a personal key from Nawiri Pamoja.</p>
     <div class="hl"><input id="skey" placeholder="Super-helper key" autocomplete="off"><button class="btn alt" onclick="setKey($('skey').value)">OK</button></div>`}
   <h3>⚙️ Settings</h3><div class="chips"><button class="chip ${S.set.entts !== false ? 'on' : ''}" onclick="S.set.entts=S.set.entts===false;save();render()">${S.set.entts !== false ? '☑' : '☐'} Use the device's voice for English that is not recorded yet</button>${tg('sw', 'Read Dholuo with the Swahili voice until recorded')}${tg('openAll', 'All lessons open')}</div>
   <p class="note">English voice: <b>${V.en ? esc(V.en.name) : '⚠ none'}</b> · Swahili voice: <b>${V.sw ? esc(V.sw.name) : 'not found'}</b>
     <button class="chip" onclick="tts('Good morning. How are you?','en')">▶ test English</button><button class="chip" onclick="tts('Oyawore. Idhi nade?','sw').then(ok=>ok||toast('No Swahili voice'))">▶ test Dholuo</button></p>
   ${deferredInstall ? `<button class="btn wide" onclick="installApp()">📲 Install on this device</button>` : iosBtnH()}
   <h3>About this app's Dholuo and voices</h3>
   ${voiceInfo()}
   <p class="note">The Dholuo in this app was written without a native speaker. <b>${chk}</b> of ${all.length} entries are checked, <b>${uns}</b> are marked “not sure”. <b>${rec}</b> of ${all.length + KIND.syl.length} have a recorded Dholuo voice, <b>${recPool('path', 'en').filter(it => hasAudio(it.id, 'en')).length}</b> of ${recPool('path', 'en').length} a recorded English voice.</p>
   <p class="note" id="offst">${offLine()}</p>
   ${COMMUNITY.by && COMMUNITY.by.length ? `<h3>Erokamano!</h3><p class="note">${COMMUNITY.by.map(esc).join(' · ')}</p>` : ''}</div>`;
}
VIEWS.helper = app => {
  if (notesNews() && !ctx.more) ctx.ndot = 1;              // the toast about notes: a dot on “More ⋯” until it is opened
  app.innerHTML = `<h2>✎ Helpers</h2><p class="note">Try anything you like. Nothing leaves this device until you tap Send.</p>
   <p class="note offwarn" id="offwarn">${offWarn()}</p>${guestLostH()}
   ${S.sup && openItems().length ? `<button class="btn wide" onclick="go('rev',{})">🔔 ${openItems().length} to check</button>` : ''}
   <div class="hl"><button class="btn" onclick="go('check',{})">✓ Check the Dholuo</button><button class="btn" onclick="go('recorder',{lang:'luo'})">🎙️ Record Dholuo</button><button class="btn" onclick="go('recorder',{lang:'en'})">🎙️ Record English</button>
   <button class="btn alt" onclick="openAdd()">+ Add our own word</button><button class="btn alt" onclick="go('dict',{from:'helper'})">📖 Find a word and fix it</button></div>
   ${guestDoorH()}
   ${iosOn() ? iosBtnH() + '<p class="note">Best before you start: Safari can delete work that is not sent after some days without a visit.</p>' : ''}
   <h3>Your name and agreement</h3>
   <input placeholder="Your name or a nickname (thank-you list)" value="${esc(S.helper.name)}" maxlength="40" oninput="S.helper.name=this.value;save()">
   <button class="chip agree ${S.helper.ok ? 'on' : ''}" onclick="S.helper.ok=!S.helper.ok;save();render()">${S.helper.ok ? '☑' : '☐'} We agree that our corrections, words and voices are published freely in the Nawiri Pamoja app (licence CC BY-SA 4.0), with our names in the thank-you list.</button>
   <h3>Send to Nawiri Pamoja</h3>
   ${CONFIG.sendUrl ? `<button class="btn wide" onclick="go('outbox')">📤 Review and send <span id="sendn"></span></button><p class="note keepw" id="keepw"></p>
   <p class="note">Everything new from this device goes straight to Nawiri Pamoja${S.lastSend ? ' (last time: ' + new Date(S.lastSend).toLocaleString() + ')' : ''}. ${S.sup ? 'You are a super-helper: your ' + S.sup.langs.map(langName).join(' and ') + ' work goes into the app directly.' : 'A super-helper checks it, then it goes into the app for everyone.'}</p>` : helperFiles()}
   <h3>Feedback and ideas</h3>
   <p class="note">A mistake or an idea? Tell us, in Dholuo or English.</p>
   <button class="btn alt wide" onclick="kmOther('helper')">💬 Write to Nawiri Pamoja</button>
   <button class="btn alt wide" onclick="go('guide')">📖 The full guide for helpers</button>
   <button class="btn alt wide hmore" aria-expanded="${ctx.more ? 'true' : 'false'}" onclick="helperMoreTap()">${ctx.more ? 'Less' : 'More ⋯'}${ctx.ndot && !ctx.more ? NDOT : ''}</button>
   ${ctx.more ? helperMoreH() : ''}
   <button class="btn alt wide" onclick="adultLeave()">Leave helper mode</button>`;
  offFill(); keepStorage().then(sendCount); refreshQueue();      // every visit (throttled; normal helpers only with notes waiting, #79); notesNews() above
  guestCount();                                                  // the guest box: only on a device with a key for Dholuo (#314)
};
/* the way in on the Learners page (#131): the same icon and name as on the profile screen (VIEWS.newp); the words after
   them did not fit one line at 320 px (147 px left beside the animal and ⋯), so the legend below explains the three */
const WAYS = {enA: '🐣 Achako', enC: '📖 Anyalo somo', luoC: '🔁 I speak English'};
function wayIn(p) { return WAYS[p.dir + p.start] || (p.dir === 'en' ? 'learns English' : 'learns Dholuo'); }
function nOf(n, w) { return n + '&nbsp;' + w + (n === 1 ? '' : 's'); }    // number and word never split: the line breaks only at “·”
/* 👥 Learners (issue #66): the children's profiles first, then what the signs in each row mean (one short paragraph each) */
VIEWS.learners = app => {
  app.innerHTML = `<h2>${tone('👥')} Learners</h2>
   ${S.profiles.map(p => { const cs = p.checks || [];
     return `<div class="dr lrn"><span class="dp">${avH(p)}</span><span class="dt"><b>${esc(p.name || '–')}</b><span class="lday">☀️<span class="hday">${sunDots(todayN(p))}</span> · 🔁 ${reviewDue(p).length}${checkDue(p) ? ' · <span class="cdue">📏 due</span>' : ''}</span><i>${p.seeds || 0}&nbsp;🌱 · ${nOf(Object.keys(p.stars).length, 'lesson')} · ${nOf(mastered(p), 'word')}</i><i class="lway">${wayIn(p)}</i>
       ${cs.slice(-3).map((c, k, a) => `<small class="chkl">${new Date(c.at).toLocaleDateString()}: ${chkLine(c, k ? a[k - 1] : cs[cs.length - a.length - 1])}</small>`).reverse().join('')}
       ${p.dir === 'en' ? `<button class="btn chkb" onclick="startCheck('${p.id}')">📏 Reading check</button>` : ''}</span>
       <button class="spk sm more" onclick="pMenu('${p.id}')" aria-label="More">⋯</button></div>`; }).join('') || '<p class="note">none yet</p>'}
   <div class="legend lexp">
     <p><b>☀️</b><span>Lessons done today. The goal is 3.</span></p>
     <p><b>🔁</b><span>Words and letters to review today.</span></p>
     <p><b>📏</b><span>Reading check: 5 minutes, the child does it alone. Do it every few weeks: the numbers show if the child really learns to read (▲ ▼ against the check before). “📏 due”: the last check is more than 4 weeks old. A part ends after 10 wrong answers at the start (“stopped early”); if the letters stop, the other parts wait (“not yet”). “not yet: r, ny …” = letters to practise. “maybe guessed” = most taps were very fast: watch the child do the next one.</span></p>
     <p><b>⋯</b><span>Rename, change the animal, delete.</span></p>
     <p><b></b><span>The way in, under the numbers: 🐣 Achako = new, learns to read Dholuo, then English · 📖 Anyalo somo = can read, English only · 🔁 I speak English = learns Dholuo. It is chosen when a child's profile is made and cannot be changed. If it was wrong, delete the profile and make a new one.</span></p>
   </div>`;
};
/* 🌈 What things mean (issue #66, 🌈 since #72): open for everyone, one short paragraph per symbol; more will come here */
VIEWS.legend = app => {
  app.innerHTML = `<h2>🌈 What things mean</h2><div class="legend">
     <p><b>🌱</b><span>Seeds. Every finished lesson gives ${SEEDS.lesson} seeds, ${SEEDS.lesson + SEEDS.first} the first time – the same for fast and slow children, right answers do not change it. The memory game and a two-player win give +${SEEDS.game}.</span></p>
     <p><b>💧</b><span>+${SEEDS.kept} 🌱 for each word the child got wrong and then right when it came again (“you kept going”; not when the child just tapped quickly).</span></p>
     <p><b>🪴</b><span>Seeds grow the child's plant: the first 🌱 sprout after ${SEEDS.sprout} seeds (about 9 lessons), then one step every ${SEEDS.stage} seeds (about 40 lessons): 🌿 → 🪴 → 🌳 → 🌳🍊 → forest.</span></p>
     <p><b>🌳</b><span>On the first screen, “Pamoja” adds up the seeds of all children on this device.</span></p>
     <p><b>☀️</b><span>Today's goal: 3 lessons. Each dot is one lesson done today. Nothing else counts across days: a missed day costs nothing.</span></p>
     <p><b>📖</b><span>The first little book: when a child passes its first booklet, the result screen shows a big 📖 🎉 and says “You read your first little book!” (once a helper has recorded it in Dholuo).</span></p>
     <p><b>🔁</b><span>Review: words and letters that are due to be practised again today (spaced repetition: what a child knows well comes back after longer breaks, what was hard comes back sooner). Only tasks the child can already do: before stage C pictures and sound, and Dholuo words made of letters it has learnt.</span></p>
     <p><b>⭐</b><span>Stars: 1–3 per lesson, depending on right answers. In reading and writing, 2 stars are needed to move on.</span></p>
     <p><b>📚</b><span>Known well: words and letters the child answered right on several different days.</span></p>
     <p><b>✅</b><span>Lessons done.</span></p>
     <p><b>🏅</b><span>Badges on “Me”: first lesson, 10/50/100 lessons, 50/200/500 words known well, used the microphone, played together, and one for each finished stage.</span></p>
   </div>`;
};
/* HELPERS.md, built into the app by build.py, so it is there without internet too */
VIEWS.guide = app => { app.innerHTML = `<button class="small-link" onclick="go('helper')">‹ Helpers</button><div class="card guide">${GUIDE}</div><button class="btn alt wide" onclick="go('helper')">‹ Helpers</button>`; };
/* ready offline (#150): sw.js installs only the page; pictures and voices are filled while the page is open and online.
   The page asks the service worker ({fill: true}); it fills for at most a minute and reports {done, total, pics, voices,
   full, more, end}. While something is missing and the device is online, the page asks again (soon after a step that ran
   out of time, otherwise every 20 s, and on 'online'). Shown in the main menu (offH(), #offs) and the helper area (#offst). */
const OFF = {k: 0, ok: false, done: 0, total: 0, pics: [0, 0], voices: [0, 0], full: false, busy: false, t: 0};
const offCan = () => /^https?:/.test(location.protocol) && 'serviceWorker' in navigator;
const offCtl = () => !!(offCan() && navigator.serviceWorker.controller);
const offReady = () => !!(offCtl() && OFF.k && OFF.ok && OFF.done >= OFF.total);
const offPct = () => !offCtl() || !OFF.total ? (offReady() ? 100 : 0) : Math.min(OFF.done < OFF.total ? 99 : 100, Math.floor(100 * OFF.done / OFF.total));
function offH() {                                          // the sign under the profiles: no new icon, understandable without reading
  if (!offCan() || (offCtl() && !OFF.k)) return '';
  if (offReady()) return '<span role="img" aria-label="Ready offline">✓ 📴</span>';
  const n = offPct() + '&nbsp;%';
  if (OFF.full) return `<span role="img" aria-label="Storage full: ${offPct()} % ready offline">⚠ ${n}</span>`;
  if (!navigator.onLine) return `<span role="img" aria-label="${offPct()} % ready offline, needs internet to go on">⏳ ${n} · 📶</span>`;
  return `<span role="img" aria-label="Getting ready offline: ${offPct()} %">⏳ ${n}</span>`;
}
const offN = n => Number(n).toLocaleString('en-US');
function offLine() {                                       // the helper area: what is ready offline on this device
  if (!offCan()) return '';
  if (offCtl() && !OFF.k) return 'Ready offline: page ✓ · checking …';
  const ok = offReady(), part = ([d, t]) => `<b>${offN(d)}</b> / ${offN(t)}`;
  return `Ready offline: page ${offCtl() ? '✓' : '⏳'}${OFF.k ? ` · pictures ${part(OFF.pics)}${OFF.voices[1] ? ` · voices ${part(OFF.voices)}` : ''}` : ''}${ok ? ' ✓'
    : OFF.full ? '' : navigator.onLine ? ' – keep Somo open with internet for a moment' : ' – open Somo with internet to finish'}`;
}
/* storage full (#312): on the main part of the Helpers page, also with “More ⋯” closed (offLine() lives under “More”) */
const offWarn = () => offCan() && OFF.full && !offReady() ? '⚠ Storage full: make space on this device, then open Somo with internet' : '';
function offShow() {
  const a = $('offs'); if (a) a.innerHTML = offH();
  const b = $('offst'); if (b) b.innerHTML = offLine();
  const w = $('offwarn'); if (w) w.textContent = offWarn();
}
function offFill() {                                       // ask the service worker to fill (one request at a time)
  if (!offCtl() || OFF.busy) return offShow();
  OFF.busy = true; clearTimeout(OFF.t);
  OFF.t = setTimeout(() => { OFF.busy = false; offFill(); }, 120000);     // no answer (worker stopped): ask again
  try { navigator.serviceWorker.controller.postMessage({fill: true}); } catch (e) { OFF.busy = false; }
  offShow();
}
function offMsg(e) {
  const r = e.data && e.data.fill; if (!r) return;
  Object.assign(OFF, {k: 1, ok: !!r.ok, done: r.done, total: r.total, pics: r.pics, voices: r.voices, full: !!r.full}); offShow();
  if (!r.end) return;
  OFF.busy = false; clearTimeout(OFF.t);
  if (!offReady() && !r.full && navigator.onLine) OFF.t = setTimeout(offFill, r.more ? 500 : 20000);
}
function offStart() {
  if (!offCan()) return;
  try { navigator.serviceWorker.register('sw.js'); } catch (e) {}
  navigator.serviceWorker.addEventListener('message', offMsg);
  navigator.serviceWorker.addEventListener('controllerchange', () => { OFF.k = 0; OFF.busy = false; offFill(); });   // first install or an update
  window.addEventListener('online', offFill);
  window.addEventListener('offline', offShow);
  offFill();
}
function delP(id) { const p = S.profiles.find(x => x.id === id); if (!p || !confirm('Delete ' + [p.av, p.name].filter(x => x).join(' ') + ' and all progress?')) return; closeModal(); S.profiles = S.profiles.filter(x => x.id !== id); if (S.cur === id) S.cur = null; save(); render(); }
/* ⋯ on a learner in the adults' area: rename, change the animal, delete (with confirmation) */
function pMenu(id) {
  const p = S.profiles.find(x => x.id === id); if (!p) return;
  sheet(`<div class="pic lg">${avH(p)}</div>${p.name ? `<div class="tt">${esc(p.name)}</div>` : ''}
    <button class="btn alt wide" onclick="pName('${id}')">✎ Rename</button><button class="btn alt wide" onclick="pAnimal('${id}')">${avH(p)} Change animal</button>
    <button class="btn warn wide" onclick="delP('${id}')">🗑 Delete</button>`, [['Close', 'closeModal()', 'alt']]);
}
function pName(id) {
  const p = S.profiles.find(x => x.id === id); if (!p) return;
  sheet(`<div class="pic lg">${avH(p)}</div><input id="pren" maxlength="16" placeholder="${NAME_PH}" autocomplete="off" value="${esc(p.name || '')}" onkeydown="if(event.key==='Enter')pNameSave('${id}')">`,
    [['✓ Save', `pNameSave('${id}')`], ['Cancel', `pMenu('${id}')`, 'alt']]);
  setTimeout(() => { try { $('pren').focus(); } catch (e) {} }, 50);
}
function pNameSave(id) { const p = S.profiles.find(x => x.id === id), n = ($('pren').value || '').trim().slice(0, 16); if (!p) return; p.name = n; save(); closeModal(); render(); }   // an empty field = no name (#313)
function pAnimal(id) {
  const p = S.profiles.find(x => x.id === id); if (!p) return;
  const own = {av: p.av, ring: p.ring || 0}, cs = freeAvs(p), on = c => c.av === own.av && c.ring === own.ring;
  sheet(`<div class="avs">${(cs.some(on) ? cs : [own].concat(cs)).map(c => `<button class="av ${on(c) ? 'on' : ''}" onclick="pAnimalSet('${id}','${c.av}',${c.ring})"><span>${avH(c)}</span></button>`).join('')}</div>`, [['Cancel', `pMenu('${id}')`, 'alt']]);
}
function pAnimalSet(id, a, r) { const p = S.profiles.find(x => x.id === id); if (!p) return; p.av = a; if (r) p.ring = r; else delete p.ring; save(); closeModal(); render(); }
const SCOPES = [['uns', 'Not sure first'], ['w', 'Words'], ['p', 'Phrases'], ['s', 'Sentences'], ['syl', 'Sounds']];
function scopeList(sc) { return sc === 'uns' ? checkable().filter(it => !S.edits[it.id] && !it.chk).sort((a, b) => (a.sure ? 1 : 0) - (b.sure ? 1 : 0)) : (KIND[sc] || []).filter(it => it.luo || S.edits[it.id]); }
VIEWS.check = app => {
  const sc = ctx.sc || 'uns'; if (!ctx.list) { ctx.list = scopeList(sc).filter(it => sc === 'uns' || (!S.edits[it.id] && !it.chk)); ctx.i = 0; }
  const chips = `<div class="chips">${SCOPES.slice(0, 4).map(s => `<button class="chip ${sc === s[0] ? 'on' : ''}" onclick="go('check',{sc:'${s[0]}'})">${s[1]}</button>`).join('')}</div>`;
  if (ctx.i >= ctx.list.length) { app.innerHTML = chips + `<div class="card"><div class="pic lg">🎉</div><div class="tt">All checked here.</div><button class="btn" onclick="go('helper')">Back</button></div>`; return; }
  const it = ctx.list[ctx.i];
  app.innerHTML = chips + `<p class="note">${ctx.i + 1} / ${ctx.list.length} · Is the Dholuo right and natural?</p>
    <div class="card"><div class="pic lg">${emo(it.pic, it)}</div><div class="tt">${esc(it.en)}</div><div class="nt big">${esc(luoOf(it))}</div>${it.sure ? '' : '<div class="tag">author was not sure</div>'}
    ${canEn(it) ? `<button class="spk" onclick="spk++;sayEn(I('${it.id}'))">🔊</button>` : ''}</div>
    <div class="row3"><button class="btn" onclick="confirmIt('${it.id}')">✓ Correct</button><button class="btn warn" onclick="openEdit('${it.id}')">✎ Fix it</button><button class="btn alt" onclick="ctx.i++;render()">Skip ›</button></div>
    <button class="small-link" onclick="go('helper')">‹ Helpers</button>`;
};
function confirmIt(id) { S.edits[id] = {luo: luoOf(I(id)), status: 'confirmed', note: (S.edits[id] || {}).note || '', at: stamp(), by: helperBy()}; save(); if (SAVEFAIL) savedToast(); if (view === 'check') ctx.i++; render(); }   // #154: a confirmation that could not be stored says so
let curEditId = null;
function closeModal() { cancelRec(); curEditId = null; REDO = null; const m = $('modal'); if (m) { m.remove(); if (m.classList.contains('lsh')) { litAt = Date.now(); litShut(); } } }   // the letters sheet (#283, #303)
function openEdit(id, ret) {          // ret: 'km' = back to the contribution menu, 'lesson' = straight back to the lesson
  const it = I(id); if (!it) return; const lost = rec && rec.fromQueue; closeModal(); curEditId = id; const e = S.edits[id] || {};
  if (lost) toast('Recording not kept');   // ✎ on the recorder's card while a clip waits (#177): dropped as before, with a word
  const d = document.createElement('div'); d.id = 'modal'; d.className = 'modal'; d.dataset.back = ret || '';
  d.innerHTML = `<div class="sheet"><h3>${emo(it.pic, it)} ${esc(it.en)}</h3><label>Dholuo</label><input id="eluo" value="${esc(luoOf(it))}">
    <label>Note (other word, dialect, how to say it …)</label><input id="enote" value="${esc(e.note || '')}"><div id="recbox">${recBox(id)}</div>
    <div class="row3"><button class="btn" onclick="saveEdit()">Save</button><button class="btn alt" onclick="editDone()">Cancel</button></div></div>`;
  document.body.appendChild(d);
}
function editDone() { const m = $('modal'), back = m && m.dataset.back; closeModal(); if (back === 'km') kmSheet(); }
function saveEdit() {
  const it = I(curEditId), v = apos($('eluo').value.trim()), note = $('enote').value.trim(), old = S.edits[it.id] || {}; if (!v) return toast('Please write the Dholuo');
  let m = '';
  if (v !== luoOf(it)) { S.edits[it.id] = {luo: v, status: v === it.luo ? 'confirmed' : 'corrected', note, at: stamp(), by: helperBy()}; m = 'Saved ✓'; }
  else if (note && note !== (old.note || '')) {          // same Dholuo, only a note: a message for the Dholuo super-helper, not "this is right"
    S.notes = S.notes || []; S.notes.push({id: it.id, lang: 'luo', text: note, ctx: itemCtx(it), at: stamp(), by: helperBy()}); m = 'Saved 💬';
  }
  save(); if (m) savedToast(m); editDone(); if (view === 'check') ctx.i++; render();
}
function openAdd() {
  closeModal(); const d = document.createElement('div'); d.id = 'modal'; d.className = 'modal';
  d.innerHTML = `<div class="sheet"><h3>+ Our own word</h3><label>English</label><input id="aen"><label>Dholuo</label><input id="aluo"><label>Picture (one emoji, not needed)</label><input id="apic" maxlength="4">
    <div class="row3"><button class="btn" onclick="saveAdd()">Save</button><button class="btn alt" onclick="closeModal()">Cancel</button></div></div>`;
  document.body.appendChild(d);
}
function saveAdd() { const en = $('aen').value.trim(), luo = apos($('aluo').value.trim()), pic = $('apic').value.trim(); if (!en || !luo) return toast('English and Dholuo, please');
  S.added.push({en, luo, pic, at: stamp(), by: helperBy()}); save(); loadAdded(); closeModal(); savedToast('Added ⭐'); render(); }
function dl(name, text) { const file = new File([text], name, {type: 'text/plain'});
  if (navigator.canShare && navigator.canShare({files: [file]})) return navigator.share({files: [file], title: name}).then(() => true, () => false);
  const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = name; document.body.appendChild(a); a.click(); a.remove(); return Promise.resolve('Downloads'); }
const helperBy = () => String(S.helper.name || '').trim().slice(0, 40);

/* ---------- recording (helpers) ---------- */
let rec = null;
const REC_BPS = 128000;   // raw quality of helpers' recordings (#153), kept as they are; the size children download is set in merge_contributions.py
async function startRec(id, lang) {
  cancelRec(); stopSound();
  if (!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder)) { toast('Recording is not available here'); return; }
  try {
    const stream = await micAsk();
    const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'].find(m => MediaRecorder.isTypeSupported(m)) || '';
    const opt = mime ? {mimeType: mime} : {}; let mr;
    try { mr = new MediaRecorder(stream, Object.assign({audioBitsPerSecond: REC_BPS}, opt)); }
    catch (e) { mr = mime ? new MediaRecorder(stream, opt) : new MediaRecorder(stream); }   // option refused: record as before, never block
    const chunks = [];
    const r = {mr, stream, id, lang, state: 'recording', blob: null, timer: null, discard: false, fromQueue: view === 'recorder' && !$('modal')};
    mr.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
    mr.onstop = () => { stream.getTracks().forEach(t => t.stop()); clearTimeout(r.timer); if (r.discard || rec !== r) return;
      r.blob = new Blob(chunks, {type: mr.mimeType || mime || 'audio/webm'}); r.state = 'pending'; r.at = Date.now(); refreshRec(); recPlayBack(r.blob); recCheck(r); };
    r.timer = setTimeout(() => { if (mr.state === 'recording') mr.stop(); }, 15000); rec = r; mr.start(); refreshRec();
  } catch (e) { const n = e && e.name;   // refused: micAsk() drew the card instead of "● Record" (#175), no toast
    if (n !== 'NotAllowedError') toast(n === 'NotFoundError' ? 'No microphone found on this device' : n === 'NotReadableError' ? 'The microphone is in use by another app' : 'Please allow the microphone'); }
}
/* The microphone was refused on this device (#175): a calm card with the way to allow it, never red. "↻ Try again" asks
   once more: the recorder starts recording, the word sheet shows "● Record" again. */
function micCard(retry) {
  const app = window.matchMedia && matchMedia('(display-mode: standalone)').matches;
  return `<div class="miccard"><p>🎙️ The microphone is switched off for Somo on this device. To switch it on: ${app
    ? 'hold the Somo icon → <b>App info</b> → <b>Permissions</b> → <b>Microphone</b> → <b>Allow</b>'
    : 'tap the lock or ⓘ next to the address at the top (or ⋮ → <b>Settings</b> → <b>Site settings</b> → <b>Microphone</b>), choose <b>Allow</b>'}, then tap <b>Try again</b>.</p><button class="btn sm" onclick="${retry}">↻ Try again</button></div>`;
}
async function micRetry() { try { (await micAsk()).getTracks().forEach(t => t.stop()); } catch (e) {} }
/* Listen back by itself (#136): one's own new clip plays once, a tap anywhere stops it. Only this clip: the review list
   never plays other helpers' clips by themselves (#148). */
let recAuto = null;
function recPlayBack(blob) { const p = playBlob(blob), a = recAuto = curAudio; p.then(() => { if (recAuto === a) recAuto = null; }); }
['pointerdown', 'touchstart', 'keydown'].forEach(e => document.addEventListener(e, () => { const a = recAuto; recAuto = null; if (a) try { a.pause(); } catch (x) {} }, {capture: true, passive: true}));
/* Quick check right after recording (#136), on the device and offline: the server's rules (audio_flags() in
   tools/merge_contributions.py) with the same numbers (CHECK = tools/check.json, injected by build.py), measured with
   Web Audio. A hint only: never blocks; the server check (ffmpeg) stays the final word. One clip at a time, nothing
   decoded is kept; a format Web Audio cannot decode gives no hint (as before). */
let recChk = Promise.resolve();
function clipLong(id) { const pre = id.split('_')[0], t = TOPICS[pre];
  return CHECK.long[CHECK.letterIds.includes(pre) ? 'letter' : CHECK.wordIds.includes(pre) || (t && t.kind === 'w') ? 'word' : 'other']; }
function clipFlags(m, id) {
  if (!m) return [];
  if (m.peak < CHECK.quiet) return ['quiet'];                    // nothing else matters then
  const f = m.dur < CHECK.short ? ['short'] : [];
  if (m.dur > clipLong(id)) f.push('long');
  if (m.clip >= CHECK.clipped) f.push('clipped');
  return f;
}
async function clipMeasure(blob) {   // {peak: dB of the loudest sample, clip: share of full-scale samples, dur: s of voice} or null
  const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (!AC || !blob) return null;
  try {
    const raw = await new Response(blob).arrayBuffer(), ac = new AC(1, 1, 48000);
    const ab = await new Promise((res, rej) => { const q = ac.decodeAudioData(raw, res, rej); if (q && q.catch) q.catch(rej); });
    const n = ab.length, k = ab.numberOfChannels, sr = ab.sampleRate; if (!n) return {peak: -99, clip: 0, dur: 0};
    let x = ab.getChannelData(0);
    if (k > 1) { const m = new Float32Array(n); for (let c = 0; c < k; c++) { const d = ab.getChannelData(c); for (let i = 0; i < n; i++) m[i] += d[i] / k; } x = m; }
    const full = CHECK.full / 32768; let top = 0, cl = 0;
    for (let i = 0; i < n; i++) { const v = x[i] < 0 ? -x[i] : x[i]; if (v > top) top = v; if (v >= full) cl++; }
    const peak = top ? 20 * Math.log10(top) : -99, gain = Math.pow(10, Math.min(30, -3 - peak) / 20);
    // seconds of voice as the server trims it: high-pass 70 Hz, the same gain, silence below -40 dB cut at both ends
    // (rms over 20 ms, 40 ms of voice needed to start), in 10 ms steps
    const hop = Math.round(sr / 100), nb = Math.floor(n / hop), e = new Float32Array(nb), a = 1 / (1 + 2 * Math.PI * 70 / sr);
    let py = 0, px = 0;
    for (let b = 0, i = 0; b < nb; b++) { let s = 0; for (let j = 0; j < hop; j++, i++) { py = a * (py + x[i] - px); px = x[i]; s += py * py; } e[b] = s / hop; }
    const thr = Math.pow(Math.pow(10, -40 / 20) / gain, 2), on = b => b + 1 < nb ? (e[b] + e[b + 1]) / 2 > thr : e[b] > thr,
      run = b => on(b) && on(b + 1) && on(b + 2) && on(b + 3);
    let s0 = -1, s1 = -1; for (let b = 0; b + 3 < nb; b++) if (run(b)) { s0 = b; break; }
    if (s0 >= 0) for (let b = nb - 4; b >= s0; b--) if (run(b)) { s1 = b + 4; break; }
    return {peak: Math.round(peak * 10) / 10, clip: cl / n, dur: s0 < 0 ? 0 : (s1 - s0) * hop / sr};
  } catch (e) { return null; }
}
async function recCheck(r) {
  const m = await (recChk = recChk.then(() => rec === r ? clipMeasure(r.blob) : null));
  if (rec !== r || r.state !== 'pending') return;
  r.warn = clipFlags(m, r.id); if (r.warn.length) refreshRec();
}
const recWarnText = w => { const t = w.map(x => REVWARN[x].split(' – ')[0]).join(' · '); return '⚠ ' + t.charAt(0).toUpperCase() + t.slice(1) + (/\?$/.test(t) ? ' Record again?' : ' – record again?'); };
function stopRec() { if (rec && rec.mr.state === 'recording') rec.mr.stop(); }
function cancelRec() { if (!rec) return; rec.discard = true; clearTimeout(rec.timer); try { if (rec.mr.state === 'recording') rec.mr.stop(); } catch (e) {} try { rec.stream.getTracks().forEach(t => t.stop()); } catch (e) {} rec = null; }
async function keepRec(main) {   // main: the big button, where "■ Stop" was – a second tap on Stop that came late is not a "✓ Keep" (#177)
  if (!rec || !rec.blob || main && Date.now() - (rec.at || 0) < 500) return; const {id, lang, blob, fromQueue} = rec;
  const ts = stamp(); save();     // keepStorage(): ask the browser to keep the recordings (#100)
  try { await DB.put(id + '|' + lang, {blob, mime: blob.type, ts, by: helperBy()}); haveLocal.add(id + '|' + lang); if (RECS) RECS.set(id + '|' + lang, ts); keepStorage(); rec = null; toast('Saved 🎙️ ✓'); revRedone(id + '|' + lang); if (fromQueue && view === 'recorder') { ctx.last = id; if (ctx.back) ctx.back = false; else if (!ctx.rd) ctx.i++; render(); } else refreshRec(); }
  catch (e) { const full = e && e.name === 'QuotaExceededError' || SAVEFAIL;   // the clip stays (#154); the long line stays 7 s: a helper reads slowly
    toast(full ? 'Could not save: the phone is full. Make space, then tap ✓ Keep again.' : 'Could not save the recording', full ? 7000 : 0); }
}
const DEL_REC = 'Delete this recording from this device?';   // the same question in the recorder, the word sheet and "Review and send" (#268)
/* 🗑 in the recorder's entry view and in the word sheet's record rows (#268): ask first, then a toast. Not inside delAudio():
   "Review and send" has asked already (obDrop) and "✗ Not good" on an own flagged clip deletes without a question (#176). */
async function recDel(id, lang) { if (!confirm(DEL_REC)) return; await delAudio(id, lang); toast('Recording removed from this device'); }
async function delAudio(id, lang) { try { await DB.del(id + '|' + lang); } catch (e) {} haveLocal.delete(id + '|' + lang); if (RECS) RECS.delete(id + '|' + lang); refreshRec(); if (view === 'recorder' || view === 'helper') render(); }
function recRow(id, lang) {
  const st = rec && rec.id === id && rec.lang === lang ? rec.state : 'idle', has = hasAudio(id, lang);
  if (st === 'recording') return `<button class="btn warn sm" onclick="stopRec()">■ Stop</button><span class="note">recording…</span>`;
  if (st === 'pending' && rec.warn && rec.warn.length) return `<p class="recwarn">${esc(recWarnText(rec.warn))}</p><button class="btn" onclick="startRec('${id}','${lang}')">↻ Again</button><button class="btn sm alt" onclick="playBlob(rec.blob)">▶ Listen</button><button class="small-link keepany" onclick="keepRec()">Keep anyway</button>`;
  if (st === 'pending') return `<button class="btn sm alt" onclick="playBlob(rec.blob)">▶ Listen</button><button class="btn sm" onclick="keepRec()">✓ Keep</button><button class="btn sm alt" onclick="startRec('${id}','${lang}')">↻ Again</button>`;
  return (micState() === 'denied' ? '' : `<button class="btn sm" onclick="startRec('${id}','${lang}')">● ${has ? 'Record again' : 'Record'}</button>`) + (has ? `<button class="btn sm alt" onclick="playAudio('${id}','${lang}')">▶</button>` : '') +
    (haveLocal.has(id + '|' + lang) ? `<button class="btn sm alt" onclick="recDel('${id}','${lang}')">🗑</button>` : '');
}
/* The recorder's entry view (#177): one big main button in one place under the card – "● Record" → "■ Stop" → "✓ Keep";
   after a hint of the quick check "↻ Again" (#136) – and the smaller ones in a row below it. Returns [main, row].
   Microphone refused (#175): the card stands in the main place. The word sheet keeps recRow(). */
function recMain(id, lang) {
  const st = rec && rec.id === id && rec.lang === lang ? rec.state : 'idle', has = hasAudio(id, lang), again = `startRec('${id}','${lang}')`,
    big = (t, f, c) => `<button class="btn recbig ${c || ''}" onclick="${f}">${t}</button>`, listen = `<button class="btn sm alt" onclick="playBlob(rec.blob)">▶ Listen</button>`;
  if (st === 'recording') return [big('■ Stop', 'stopRec()', 'warn'), '<span class="note">recording…</span>'];
  if (st === 'pending' && rec.warn && rec.warn.length) return [big('↻ Again', `recAgain('${id}','${lang}')`), `<p class="recwarn">${esc(recWarnText(rec.warn))}</p>${listen}<button class="small-link keepany" onclick="keepRec()">Keep anyway</button>`];
  if (st === 'pending') return [big('✓ Keep', 'keepRec(1)'), listen + `<button class="btn sm alt" onclick="${again}">↻ Again</button>`];
  return [micState() === 'denied' ? micCard(again) : big('● ' + (has ? 'Record again' : 'Record'), again),
    (has ? `<button class="btn sm alt" onclick="playAudio('${id}','${lang}')">▶ Listen</button>` : '') + (haveLocal.has(id + '|' + lang) ? `<button class="btn sm alt" onclick="recDel('${id}','${lang}')">🗑</button>` : '')];
}
function recAgain(id, lang) { if (rec && Date.now() - (rec.at || 0) < 500) return; startRec(id, lang); }   // as "✓ Keep": a late second tap on Stop does not throw the clip away
function recBox(id) { const off = micState() === 'denied';   // refused (#175): one card, the rows keep ▶ and 🗑
  return (off ? micCard('micRetry()') : '') + ['luo', 'en'].filter(l => l === 'luo' || I(id).en).map(l => [l, recRow(id, l)]).filter(x => !off || x[1])
    .map(([l, h]) => `<div class="recline"><b>${l === 'luo' ? 'Dholuo' : 'English'}</b>${h}</div>`).join(''); }
function refreshRec() { const b = $('recbox'); if (b && curEditId) b.innerHTML = recBox(curEditId); if ((view === 'recorder' || view === 'guest') && !$('modal')) render(); }
const RSCOPES = [['plan', '📋 Plan'], ['path', 'In lesson order'], ['syl', 'Sounds'], ['w', 'Words'], ['p', 'Phrases'], ['s', 'Sentences'], ['g', 'Built sentences, letters, names'], ['abc', 'English letters'], ['sw', 'Little words'], ['ins', 'Instructions']];
const NUMID = ['num_zero', 'num_one', 'num_two', 'num_three', 'num_four', 'num_five', 'num_six', 'num_seven', 'num_eight', 'num_nine'];
function lessonOrder(lang, at) {      // the order in which children meet things: record from the top
  let later = [], stage = null;                          // built sentences come after the words of the same stage
  const out = [], seen = new Set(), add = id => { if (id && ITEMS[id] && !seen.has(id)) { seen.add(id); out.push(ITEMS[id]); if (at && stage) at.set(id, stage); } };
  if (lang === 'luo') KIND.syl.forEach(it => add(it.id));
  PATH.forEach(u => {
    if (u.stage !== stage) { later.forEach(add); later = []; stage = u.stage; }
    if (u.kind === 'LT') add(KEYW[u.l]);
    if (u.kind === 'EL' || u.kind === 'CAP') (u.letters || []).forEach(c => add('abc_' + c.toLowerCase()));
    if (u.kind === 'CAP') u.letters.forEach(c => add('name_' + c.toLowerCase()));
    if (u.kind === 'NUM') u.digits.forEach(d => add(NUMID[d]));
    (u.ids || []).forEach(add);
    if (u.kind === 'PAT') later.push(...GEN[u.pat.id]);
    if (u.kind === 'DO') later.push(...GEN.do);
    if (u.kind === 'ST') u.story.qs.forEach(x => add(x.say));
    if (u.kind === 'SW') later.push(...u.sw.tf);
  });
  later.forEach(add); stage = null;                      // at (a Map, optional): id → stage of the first unit that uses it
  ['w', 'p', 's', 'g', 'sw', 'abc'].forEach(k => (KIND[k] || []).forEach(it => add(it.id)));
  return out;
}
/* The recording plan (#136, Dholuo only): the blocks in the order the Dholuo super-helper records them (her list in
   Todoist). Reordering, adding or splitting a block is a change to this table only: e icon, en name, items(o) the entries
   in their order inside the block (o = lessonOrder('luo') once: o.list, o.at id → stage). An entry already in an earlier
   block is left out of later ones. After the first five: one block per stage of the path, in path order (#179; made from
   PATH and ALL_STAGES, so a new stage gets its block by itself), each with the entries whose first unit is in that stage;
   entries in no unit last. Entries without Dholuo text are left out, except instructions (she writes them first, ✎).
   An empty block is not shown. */
const PLAN_INTO = {A: 'Listening words', B: 'Reading words'};   // what is left of these stages joins their own block (today one word: num_zero)
const RPLAN = [
  {e: '🔤', en: 'Sounds', items: () => KIND.syl},                       // the syllables and vowels of stage B: children learn to read with them
  {e: '🗣️', en: 'Instructions', items: () => ['ins_animal', 'ins_name', 'ins_way_new', 'ins_way_read', 'ins_way_luo'].map(id => ITEMS[id]).concat(KIND.ins || [])},   // the start screens first (until then: English there)
  {e: '👂', en: 'Listening words', items: () => planUnits(u => u.stage === 'A')},
  {e: '✏️', en: 'Reading words', items: planReadWords},                  // key word and picture words of each letter lesson of stage B
  {e: '📖', en: 'Booklets', items: () => planUnits(u => u.stage === 'B' && u.kind === 'BK')},
  ...[...new Set(PATH.map(u => u.stage))].map(id => ALL_STAGES.find(s => s.id === id) || {id, e: '🎙️', en: id})
    .map(s => ({e: s.e, en: s.en, st: s.id, into: PLAN_INTO[s.id], items: o => o.list.filter(it => o.at.get(it.id) === s.id)})),
  {e: '🎙️', en: 'Everything else', items: o => o.list.filter(it => !o.at.has(it.id))}
];
const planUnits = f => [].concat(...PATH.filter(f).map(u => (u.ids || []).map(id => ITEMS[id])));
function planReadWords() { const out = [];
  PATH.forEach(u => { if (u.stage !== 'B' || u.kind !== 'LT') return; out.push(ITEMS[KEYW[u.l]]);
    out.push(...decWords(u.known, true).filter(it => LG(luoOf(it)).includes(u.l)).sort((a, b) => luoOf(a).length - luoOf(b).length)); });
  return out;
}
let planMemo = null;
function planBlocks() {          // [{e, en, items}] + at: id → block; computed again only when entries or texts change
  const key = Object.keys(ITEMS).length + ':' + Object.keys(S.edits).length + ':' + S.added.length;
  if (planMemo && planMemo.key === key) return planMemo;
  const seen = new Set(), at = new Map(), B = [], o = {at: new Map()};
  o.list = lessonOrder('luo', o.at);
  RPLAN.forEach(r => { const items = r.items(o).filter(it => it && !seen.has(it.id) && (it.kind === 'ins' || luoOf(it)) && seen.add(it.id));
    if (!items.length) return; const j = r.into ? B.findIndex(b => b.en === r.into) : -1, k = j < 0 ? B.length : j;
    items.forEach(it => at.set(it.id, k)); if (j < 0) B.push({e: r.e, en: r.en, st: r.st, items}); else B[j].items.push(...items); });
  return planMemo = {key, B, at};
}
function planDone(P) {           // recorded entries per block: one pass over what is recorded (this device + published), not per entry
  const n = P.B.map(() => 0), seen = new Set(), one = id => { if (seen.has(id)) return; seen.add(id); const i = P.at.get(id); if (i !== undefined) n[i]++; };
  haveLocal.forEach(k => { const j = k.lastIndexOf('|'); if (k.slice(j + 1) === 'luo') one(k.slice(0, j)); });
  Object.keys(hosted.luo || {}).forEach(one);
  return n;
}
const planBar = (d, n) => `<span class="pbar"><i style="width:${n ? Math.round(100 * d / n) : 0}%"></i></span>`;
function planGo() { const P = planBlocks(), n = planDone(P), i = P.B.findIndex((b, j) => n[j] < b.items.length); go('recorder', {lang: 'luo', sc: 'plan', blk: i < 0 ? 0 : i}); }
function planView(app, chips) {
  const P = planBlocks(), n = planDone(P), open = P.B.some((b, i) => n[i] < b.items.length);
  app.innerHTML = chips + `<p class="note">One block at a time, from the top. ▶ starts where you stopped.</p><div class="plan">${P.B.map((b, i) => { const ok = n[i] >= b.items.length;
      return `<button class="prow ${ok ? 'ok' : ''}" onclick="go('recorder',{lang:'luo',sc:'plan',blk:${i}})"><span class="pe">${b.e}</span><span class="pn">${i + 1} · ${esc(b.en)}${planBar(n[i], b.items.length)}</span><b>${n[i]} / ${b.items.length}</b><span class="pk">${ok ? '✓' : ''}</span></button>`; }).join('')}</div>
    ${open ? `<button class="btn wide pgo" onclick="planGo()">▶ Continue</button>` : `<div class="card"><div class="pic lg">🎉</div><div class="tt">All recorded!</div></div>`}
    <div class="revtop"><button class="small-link" onclick="go('helper')">‹ Helpers</button>${sendNowPill()}</div>`;
}
/* The end of a block: done, or what is still left (skipped). Done shows what is not sent yet (#174): only a confirmed send
   counts, a file is a backup. N = unsentSum() (#177: the same sum as the Helpers page – texts, new words, notes, review
   answers and recordings; RECS read once); online with N > 0 sending is the main button. */
function planEnd(app, top, blk, left) {
  if (!left && !RECS) { app.innerHTML = top + '<div class="card pdone"><div class="pic lg">⏳</div></div>'; recScan().then(() => { if (view === 'recorder' && !$('modal')) render(); }); return; }
  const P = planBlocks(), more = P.B.findIndex((b, j) => j > blk && planDone(P)[j] < b.items.length), online = CONFIG.sendUrl && navigator.onLine, n = left ? 0 : unsentSum();
  const state = !n ? `<p class="psent">✓ Sent</p>` : online ? `<p class="note punsent">📤 ${n} not sent yet</p><button class="btn wide" onclick="sendAll()">📤 Send now</button>`
    : `<p class="note punsent">📤 ${n} not sent yet. They are safe on this phone – send when you have internet.</p><button class="btn alt" onclick="exportAll(false)">💾 Save a backup file</button>`;
  app.innerHTML = top + (left ? `<div class="card"><div class="tt">${left} still to record here</div><button class="btn" onclick="go('recorder',{lang:'luo',sc:'plan',blk:${blk}})">↻ Once more</button></div>`
    : `<div class="card pdone"><div class="pic lg">✓</div><div class="tt">Block done – Erokamano!</div>${state}</div>`)
    + (more >= 0 ? `<button class="btn wide pgo ${n && online ? 'alt' : ''}" onclick="go('recorder',{lang:'luo',sc:'plan',blk:${more}})">▶ Block ${more + 1} · ${esc(P.B[more].en)}</button>` : '')
    + (!left && ctx.last && I(ctx.last) ? `<div class="recnav"><button class="small-link lastone" onclick="ctx.back=true;render()">‹ Last one</button></div>` : '')
    + `<div class="revtop"><button class="small-link" onclick="go('recorder',{lang:'luo',sc:'plan'})">‹ Plan</button></div>`;
}
const sayText = (it, lang) => lang === 'en' ? (it.letter ? it.letter.toUpperCase() + ' … ' + it.en : it.en) : luoOf(it);
/* "Instructions" (issue #135): in Dholuo also the lines without Dholuo yet – the Dholuo super-helper writes it first (✎) */
function recPool(sc, lang) { return (sc === 'path' ? lessonOrder(lang) : (KIND[sc] || [])).filter(it => sayText(it, lang) || sc === 'ins'); }
VIEWS.recorder = app => {
  let lang = ctx.lang || 'luo', sc = ctx.sc || (lang === 'luo' ? 'plan' : 'path'); if (sc === 'plan' && lang !== 'luo') sc = 'path';   // the plan is for Dholuo only
  ctx.lang = lang; ctx.sc = sc;
  const scopes = `<div class="chips"><button class="chip ${lang === 'luo' ? 'on' : ''}" onclick="go('recorder',{lang:'luo'})">Dholuo</button><button class="chip ${lang === 'en' ? 'on' : ''}" onclick="go('recorder',{lang:'en'})">English</button></div>
    <div class="chips">${RSCOPES.filter(r => lang === 'en' ? !['syl', 'plan'].includes(r[0]) : !['abc', 'sw'].includes(r[0])).map(r => `<button class="chip ${sc === r[0] ? 'on' : ''}" onclick="go('recorder',{sc:'${r[0]}',lang:'${lang}'})">${r[1]}</button>`).join('')}</div>`;
  if (sc === 'plan' && ctx.blk == null) return planView(app, scopes);
  const P = sc === 'plan' ? planBlocks() : null, blk = P ? Math.min(Math.max(+ctx.blk || 0, 0), P.B.length - 1) : -1;
  const pool = P ? P.B[blk].items : recPool(sc, lang);
  /* "Recorded (N)" (#193; since #267 in every list and in each block of the plan): a switch lists the entries of the list
     or block that have a voice (`ctx.rd`), to listen, record again, 🗑 or ✎. Without it: as before. N counts what "Recorded
     here" and the block's count count (`hasAudio()`: on this device or published), so an entry whose take is published but
     no longer on this device (🗑 after a send, another device, cleared browser data) can still be reached. The switch has
     its own line from the start (pale and not a button at 0), so the main button below never moves when recordings come. */
  const mine = pool.filter(it => hasAudio(it.id, lang)), rd = !!ctx.rd, at = P ? `,blk:${blk}` : '';
  const done = P ? planDone(P)[blk] : mine.length;      // the same number: planDone() counts what hasAudio() counts, in one pass
  if (!ctx.list) { ctx.list = rd ? mine : pool.filter(it => !hasAudio(it.id, lang)); ctx.i = rd ? -1 : 0; }
  const rdSw = mine.length || rd ? `<button class="chip ${rd ? 'on' : ''}" onclick="go('recorder',{lang:'${lang}',sc:'${sc}'${at}${rd ? '' : ',rd:1'}})">Recorded (${mine.length})</button>` : `<span class="chip off">Recorded (0)</span>`;
  const L = ctx.list, out = P ? `<button class="small-link" onclick="go('recorder',{lang:'luo',sc:'plan'})">‹ Plan</button>` : `<button class="small-link" onclick="go('helper')">‹ Helpers</button>`;
  const chips = scopes + (P ? `<p class="note ptop"><b>Block ${blk + 1} · ${P.B[blk].e} ${esc(P.B[blk].en)} · ${done} / ${pool.length}</b>${planBar(done, pool.length)}</p><div class="recd">${rdSw}</div>`
    : `<div class="recd"><p class="note">Recorded here: <b>${done}</b> of ${pool.length}</p>${rdSw}</div>`);
  if (rd && (ctx.i < 0 || ctx.i >= L.length)) { ctx.i = -1;   // the list of what is recorded here: tap one
    app.innerHTML = chips + (L.length ? `<p class="note">Tap one to listen, record it again or correct it.</p><div class="chips rdl">${L.map((x, k) => { const t = sayText(x, lang) || x.en; return `<button class="chip ${x.kind === 'ins' || / /.test(t) ? 'line' : ''}" onclick="ctx.i=${k};render()">${esc(t)}</button>`; }).join('')}</div>`
      : `<div class="card"><div class="tt">Nothing recorded here on this device.</div></div>`) + `<div class="revtop">${out}${sendNowPill()}</div>`;
    return; }
  const back = !rd && ctx.back && ctx.last && I(ctx.last);          // "‹ Last one": also from the end of a block, where the entry kept last was its last one
  if (P && ctx.i >= L.length && !back) return planEnd(app, chips, blk, pool.length - done);
  if (ctx.i >= L.length && !back) { app.innerHTML = chips + `<div class="card"><div class="pic lg">🎉</div><div class="tt">${L.length ? 'All recorded!' : 'Everything here has a voice already.'}</div><button class="btn" onclick="go('helper')">Back to helpers</button></div>`; return; }
  const it = back || L[ctx.i], other = lang === 'en' ? luoOf(it) : it.en, tip = sc === 'syl' || it.kind === 'syl' ? 'Sounds are the most important: children learn to read with them.' : sc === 'ins' || it.kind === 'ins' ? 'Children who cannot read hear this before a task. Say it kindly, like a teacher.' : lang === 'en' ? 'Speak slowly and clearly, like a good teacher. Not too loud.' : 'Wrong text? Tap ✎.';
  const write = !sayText(it, lang);          // an instruction without Dholuo yet: write it first (✎), then record
  /* #177: one main button in one place, the smaller ones below; no way past a clip that is recording or waiting ("Skip ›",
     "‹ Last one", "Next ›" and the "📤 Send now" pill come back after "✓ Keep" or "↻ Again": the send sheet dropped the
     clip without a word, and the view went on showing "✓ Keep" for a clip that was gone). "‹ Last one" shows the entry kept last in this visit,
     "Next ›" goes back to where she was (a new take kept there does the same). */
  const busy = rec && rec.id === it.id, [main, row] = write ? [`<button class="btn recbig" onclick="openEdit('${it.id}')">✎ Write the Dholuo</button>`, ''] : recMain(it.id, lang);
  const nav = busy ? '' : rd ? `<button class="small-link" onclick="ctx.i=-1;render()">‹ All recorded</button><button class="btn sm alt" onclick="ctx.i++;render()">Next ›</button>`
    : back ? `<button class="btn sm alt" onclick="ctx.back=false;render()">Next ›</button>`
    : (ctx.last ? `<button class="small-link lastone" onclick="ctx.back=true;render()">‹ Last one</button>` : '') + `<button class="btn sm alt" onclick="cancelRec();ctx.i++;render()">Skip ›</button>`;
  app.innerHTML = chips + `<p class="note">${back || rd ? (hasAudio(it.id, lang) ? 'Kept already. ▶ Listen, or record it again.' : 'Say it once, clearly.') : `${ctx.i + 1} / ${L.length} · ${write ? 'No Dholuo yet. Write it first, then record it.' : 'Say it once, clearly. ' + tip}`}</p>
    <div class="card">${['syl', 'abc'].includes(it.kind) || it.kind === 'g' && !it.luo ? '' : `<button class="pen" onclick="openEdit('${it.id}')">✎</button>`}<div class="pic lg ${it.kind === 'syl' ? 'txt' : ''}">${emo(it.pic, it)}</div>
    <div class="tt">${write ? '…' : esc(sayText(it, lang))}</div>${other ? `<div class="nt">${esc(other)}</div>` : ''}</div>
    <div class="recline c recmain">${main}</div><div class="recline c recsub">${row}</div><div class="recnav">${nav}</div><div class="revtop">${out}${busy ? '' : sendNowPill()}</div>`;
};
const b64 = blob => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(',')[1]); r.onerror = rej; r.readAsDataURL(blob); });
/* One file with everything from this device. tools/merge_contributions.py turns these files into the published app.
   A file is a backup, not a send (#174): it holds everything newer than the last file (also what was sent already) and
   moves only S.lastFile. Nothing counts as sent: only a send the Worker confirmed does (doSend → S.lastSend). */
async function exportAll(all) {
  if (!S.helper.ok) return agreeSheet('exportAll(' + !!all + ')', 'save the file');
  const since = all ? 0 : (+S.lastFile || 0), now = stamp();
  try { const {edits, added, audio, notes} = await collect(since), decisions = answersSince(since);
    const n = Object.keys(edits).length + added.length + Object.keys(audio).length + notes.length + decisions.length;
    if (!n) { toast(all ? 'Nothing to save yet' : 'Nothing new since the last file'); return; }
    const by = helperBy(), day = new Date().toISOString().slice(0, 16).replace(':', '').replace('T', '-'),
      name = 'nawiri-contrib-' + (slug(by) || 'helper') + '-' + day + '-' + S.dev + (all ? '-all' : '') + '.txt';
    const ok = await dl(name, JSON.stringify({...contribHead(since), edits, added, notes, audio, decisions}));
    if (ok) { S.lastFile = now; save(); toast('💾 File saved ✓' + (ok === 'Downloads' ? ' · in Downloads: ' + name : '')); render(); }
  } catch (e) { toast('Export failed'); }
}
async function importAny(f) {
  if (!f) return; let d = null;
  try { d = JSON.parse(await f.text()); } catch (e) {}
  if (!d || !/^nawiri-pamoja-(contrib|edits|audio)$/.test(d.app || '')) { toast('This file is not from this app'); return; }
  const fat = Date.parse(d.at) || 0, who = x => String(x || d.by || '').slice(0, 40); let n = 0, a = 0, top = 0;
  Object.keys(d.edits || {}).forEach(k => { const e = d.edits[k], old = S.edits[k], at = (e && +e.at) || fat;
    if (ITEMS[k] && e && typeof e.luo === 'string' && e.luo && e.luo.length < 300 && (!old || at > (old.at || 0))) {
      S.edits[k] = {luo: e.luo, status: e.status === 'corrected' ? 'corrected' : 'confirmed', note: String(e.note || '').slice(0, 300), at, by: who(e.by)}; top = Math.max(top, +at || 0); n++; } });
  (d.added || []).forEach(w => { if (w && typeof w.en === 'string' && typeof w.luo === 'string' && w.en && w.luo && !S.added.some(x => x.en === w.en)) {
    S.added.push({en: w.en.slice(0, 80), luo: w.luo.slice(0, 80), pic: String(w.pic || '').slice(0, 4), at: +w.at || fat, by: who(w.by)}); top = Math.max(top, +w.at || fat); n++; } });
  try { for (const [k, v] of Object.entries(d.audio || {})) {
      if (!/^[a-z0-9_-]+\|(luo|en)$/.test(k) || !v || typeof v.data !== 'string' || !/^audio\/[a-z0-9.+-]+(;.*)?$/i.test(v.mime || '') || v.data.length > 3e6) continue;
      const old = haveLocal.has(k) ? await DB.get(k) : null; if (old && (old.ts || 0) >= (v.ts || 0)) continue; const ts = v.ts || Date.now(); top = Math.max(top, +ts || 0);
      const bin = atob(v.data), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      await DB.put(k, {blob: new Blob([u], {type: v.mime}), mime: v.mime, ts, by: who(v.by)}); haveLocal.add(k); a++; }
  } catch (e) { toast('Some recordings could not be saved'); }
  if (top > (+S.lastStamp || 0)) S.lastStamp = top;          // imported work keeps its own stamps; the app's next stamp is newer (#151)
  RECS = null; save(); loadAdded(); toast('Imported ' + n + ' entries and ' + a + ' recordings ✓'); render();
}

VIEWS.chkres = app => {
  const p = S.profiles.find(x => x.id === ctx.pid), cs = p.checks || [], c = cs[cs.length - 1], prev = cs[cs.length - 2];
  app.innerHTML = `<div class="card res"><div class="pic xl">${avH(p)}</div><div class="tt">Erokamano!</div><div class="pic lg">✅</div></div>
    <div class="card"><table class="chk">${CHECK_PARTS.map(([n, e, txt, secs]) => { const v = c.r[n], w = prev && prev.r[n], d = w && !v.skip && !w.skip ? v.ok - w.ok : null;   // no stars, no verdict for the child (#110)
      return `<tr><td>${e}</td><td>${esc(txt.split(':')[0])}</td><td>${v.skip ? 'not yet' : `<b>${v.ok}</b>${secs ? ' / min' : ' / 4'}`}</td><td>${d === null ? '' : d > 0 ? '▲ ' + d : d < 0 ? '▼ ' + -d : '='}</td></tr>`; }).join('')}</table>
    <p class="note">Correct answers ${'in one minute'} (writing: of 4). ${prev ? 'Compared with ' + new Date(prev.at).toLocaleDateString() + '.' : 'Repeat the check every few weeks to see progress.'}</p></div>
    <button class="go" onclick="go('home')">${icon('next', '▶')}</button>`;
};

/* ================= THE GUEST DOOR (#314) =================
   A helper in the helper area hands the device to a guest who needs no reading, no English and no keyboard: a picture,
   its Dholuo word, one big button. The owner types the guest's name once (“Who is recording?”); it is the `by` of every
   recording from the door (empty: the fixed word “Guests”, never the owner's name). Opening the door ends helper mode;
   ✕ and the back key go to where ⚙ was first tapped (adultLeave), never to the Helpers page.
   Where it goes: on a device without a super-helper key for Dholuo (no S.sup, or S.sup.langs without 'luo') into np_audio
   like the owner's own recordings (heard here at once, in the recorder's lists, in “Review and send”, sent with her next
   send and checked by a super-helper). On a device whose key covers Dholuo, everything in np_audio goes into the app
   directly, so a guest's recording waits in a database of its own, np_guest (GDB), until the super-helper has listened to
   it and kept it (VIEWS.guestbox). The box is in no lesson, list, counter, send or file (decided by Philipp: voices nobody
   has listened to yet; until then they exist only on this device). */
const GUEST_BY = 'Guests', GUEST_WAIT = 500;          // again and next take no tap in the first 0.5 s after the stop (#177)
const GUEST_HOLD = 700;                               // stop takes no tap in the first 0.7 s after the start: a guest's double tap (#319)
let GBOX = null, GLOST = false;                       // GBOX: the box, Map 'id|luo' → {ts, by, warn}; null = not read or no box. GLOST: a guest's recording was not saved
const guestBoxOn = () => !!(S.sup && (S.sup.langs || []).includes('luo'));     // the server trusts a key per language
async function guestScan() {                          // reads the box; never opens (so never makes) np_guest on a device without a Dholuo key
  if (!guestBoxOn()) { GBOX = null; return null; }
  const m = new Map(); try { for (const k of await GDB.keys()) { const r = await GDB.get(k); if (r && r.blob) m.set(k, {ts: r.ts || 0, by: r.by || GUEST_BY, warn: r.warn || []}); } } catch (e) {}
  return GBOX = m;
}
function guestCount() {                               // the Helpers page: draw again when the number in the box changed
  if (!guestBoxOn()) { GBOX = null; return; }
  const before = GBOX ? GBOX.size : -1;
  guestScan().then(m => { const typing = document.activeElement && /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
    if (m && m.size !== before && m.size + before > -1 && view === 'helper' && !$('modal') && !typing) render(); });
}
function guestDoorH() {                               // under the five work buttons of the Helpers page
  const box = guestBoxOn(), n = box && GBOX ? GBOX.size : 0;
  return `<button class="btn alt wide gdoor" onclick="guestOpen()">🎙️ Let a guest record</button>
   <p class="note gdoorl">Hand the device over. Your guest sees a picture, its word and one big button.${box ? ' You listen to every recording before it counts.' : ''}</p>
   ${ctx.gmic != null ? micCard('guestTry()') : ''}${n ? `<button class="btn wide gboxb" onclick="go('guestbox')">${n} from guests: listen</button>` : ''}`;
}
function guestLostH() {                               // the owner's next visit after a guest's recording could not be saved
  if (S.guestLost || GLOST) { ctx.glost = 1; GLOST = false; delete S.guestLost; save(); }
  return ctx.glost ? `<p class="note glost"><b>⚠ A guest's recording was not saved: this device is full. Make some space.</b></p>` : '';
}
const guestSheet = (val, btns) => sheet(`<div class="tt">Who is recording?</div><input id="gname" maxlength="40" placeholder="Name or a nickname" autocomplete="off" value="${esc(val || '')}" onkeydown="if(event.key==='Enter')$('modal').querySelector('.sendb .btn').click()">
    <p class="note">The name will stand in the thank-you list, for everyone to see. Ask your guest. You can leave it empty.</p>`, btns);
const guestName = () => String(($('gname') || {}).value || '').trim().slice(0, 40);   // as a helper's name (helperBy)
function guestOpen() { guestSheet('', [['▶ Open the door', 'guestGo()'], ['Cancel', 'closeModal()', 'alt']]); }
function guestTry() { guestGo(ctx.gmic || ''); }      // “↻ Try again” of the microphone card
async function guestGo(retry) {
  const name = retry != null ? retry : guestName(); closeModal();
  if (!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder)) { toast('Recording is not available here'); return; }
  try { (await micAsk()).getTracks().forEach(t => t.stop()); }      // the system's question lands with the owner, not the guest
  catch (e) { const n = e && e.name;                  // refused: the door does not open; the page shows the recorder's card (micCard)
    if (view === 'helper') { ctx.gmic = name; render(); const c = document.querySelector('#app .miccard'); if (c && c.scrollIntoView) c.scrollIntoView({block: 'center'}); }   // the card lies below the window on a small phone: without this nothing seems to happen
    if (n !== 'NotAllowedError') toast(n === 'NotFoundError' ? 'No microphone found on this device' : n === 'NotReadableError' ? 'The microphone is in use by another app' : 'Please allow the microphone');
    return; }
  if (view !== 'helper' || !helper) return;           // she left (or helper mode ended) meanwhile
  if (guestBoxOn()) await guestScan();
  lockHelper();                                       // from the door nobody gets into the helper area without the sum or the PIN
  go('guest', {name, list: guestList(), i: -1}); guestStep(); render();
}
/* Which entries: only words with a picture (not the English reading copies cvc/tr), first the words of stage A (the list
   voiceInfo counts), then the other words in course order; never one whose picture is text (the numbers, = and ½: the
   guest needs no reading), never one that is “not sure”, has a Dholuo recording
   (published or on this device) or lies in the box. The list is walked once: a passed entry does not come back. */
const GUEST_TXT = /^[\w½=']+$/;                     // text as a “picture” (as picH): the numbers 1–500, = and ½. A guest who does not read sees “21” above *piero ariyo gachiel*
const guestOk = it => !!it && it.kind === 'w' && it.picOk && !GUEST_TXT.test(it.pic) && !['cvc', 'tr'].includes(it.topic) && !!luoOf(it) && statusOf(it) !== 'unsure' && !hasAudio(it.id, 'luo') && !(GBOX && GBOX.has(it.id + '|luo'));
function guestList() { const a = stageAWords(), seen = new Set(a.map(it => it.id));
  return a.concat(lessonOrder('luo').filter(it => it.kind === 'w' && !seen.has(it.id))).filter(guestOk).map(it => it.id); }
function guestStep() { const L = ctx.list || []; do ctx.i++; while (ctx.i < L.length && !guestOk(I(L[ctx.i]))); }
const guestBy = () => String(ctx.name || '').trim().slice(0, 40) || GUEST_BY;
/* The guest's screen: no English and no other running text in any state (only the guest's name, the Dholuo word and
   “Erokamano!”); icons only (record, stop, listen, again, next, close, edit). The spoken line plays once when the door
   opens, only as a Dholuo recording (as insAuto), never the device voice; until it is recorded the door is silent. */
VIEWS.guest = app => {
  if (!ctx.said) { ctx.said = 1; insPlay([[I('ins_guest'), ['luo']]]); }
  const L = ctx.list || [], it = ctx.end || ctx.i >= L.length ? null : I(L[ctx.i]), r = rec && it && rec.id === it.id && rec.lang === 'luo' ? rec : null, st = r ? r.state : 'idle';
  const b = (cls, f, ic) => `<button class="bigspk ${cls}" onclick="${f}">${ic}</button>`, gap = '<span class="bigspk gsm ghost"></span>';
  const top = `<div class="sxtop gtop"><button class="x" onclick="adultLeave()">${icon('close', '✕')}</button>
    <button class="gname${r || ctx.thx || !it ? ' ghost' : ''}" onclick="guestRename()">${ctx.name ? `<b>${esc(ctx.name)}</b>` : ''}${icon('edit', '✎')}</button>
    ${hasAudio('ins_guest', 'luo') ? `<button class="hint gins" onclick="stopSound();insPlay([[I('ins_guest'),['luo']]])">${icon('listen', '🔊')}</button>` : ''}</div>`;
  const thanks = `<div class="card gcard gthx"><div class="pic xl">${emo('⭐')}</div>${readH('Erokamano!')}</div>`;
  let body;
  if (!it) body = thanks + `<div class="grow">${b('gbig gx', 'adultLeave()', icon('close', '✕'))}</div>`;     // the end of the list, or a recording that could not be saved
  else {
    // with a flag of the quick check ↻ is big and ▶ small and white; “almost no voice” (quiet) cannot be kept: there ▶ drops the clip and goes on, as before a recording (#319)
    const warn = r && r.warn && r.warn.length, quiet = warn && r.warn.includes('quiet'), row = st === 'recording' ? [gap, b('gbig rec on', 'guestStop()', icon('stop', '⏹')), gap]
      : st === 'pending' ? (warn ? [quiet ? b('gsm gskip', 'guestDrop()', icon('next', '▶')) : b('gsm gnext', 'guestKeep()', icon('next', '▶')), b('gbig gagain', 'guestAgain()', icon('again', '↻')), b('gsm', 'playBlob(rec.blob)', icon('listen', '🔊'))]
        : [b('gsm gagain', 'guestAgain()', icon('again', '↻')), b('gbig gnext', 'guestKeep()', icon('next', '▶')), b('gsm', 'playBlob(rec.blob)', icon('listen', '🔊'))])
      : [gap, b('gbig rec', `guestRec('${it.id}')`, icon('record', '🎙️')), b('gsm gskip', 'guestSkip()', icon('next', '▶'))];
    body = (ctx.thx ? thanks : `<div class="card gcard"><div class="gpic">${picH(it, 'xl').replace(/ alt="[^"]*"/g, ' alt=""')}</div>${readH(luoOf(it))}</div>`) + `<div class="grow${ctx.thx ? ' ghost' : ''}">${row.join('')}</div>`;
  }
  app.innerHTML = `<div class="sx gst">${top}<div class="exb">${body}</div></div>`;
  app.querySelectorAll('.gcard').forEach(readFit);
};
function guestRename() { if (rec) return; guestSheet(ctx.name, [['OK', 'guestNameSet()'], ['Cancel', 'closeModal()', 'alt']]); }   // the next guest, without leaving the door
function guestNameSet() { const n = guestName(); closeModal(); if (view === 'guest') { ctx.name = n; render(); } }
function guestSkip() { if (rec) return; guestStep(); render(); }
function guestDrop() { const r = rec; if (!r || r.state !== 'pending' || r.saving || !(r.warn || []).includes('quiet') || Date.now() - (r.at || 0) < GUEST_WAIT) return; stopSound(); cancelRec(); guestStep(); render(); }   // a clip without a voice: go on without it (a guest who does not know the word must not turn in a circle)
async function guestRec(id) { await startRec(id, 'luo'); if (rec && rec.id === id && rec.state === 'recording' && !rec.t0) rec.t0 = Date.now(); }   // t0: when stop appeared
function guestStop() { const r = rec; if (!r || r.state !== 'recording' || Date.now() - (r.t0 || 0) < GUEST_HOLD) return; stopRec(); }   // the 15 s limit stays (startRec)
function guestAgain() { const r = rec; if (!r || Date.now() - (r.at || 0) < GUEST_WAIT) return; guestRec(r.id); }
async function guestKeep() {                          // next with a recording: keep it and go on (there is no ✓ at the door)
  const r = rec, me = ctx; if (!r || r.state !== 'pending' || !r.blob || r.saving || (r.warn || []).includes('quiet') || Date.now() - (r.at || 0) < GUEST_WAIT) return;
  r.saving = true; stopSound();
  const k = r.id + '|luo', by = guestBy(), ts = stamp(), warn = r.warn || [], box = guestBoxOn(); save();
  try {
    if (box) { await GDB.put(k, {blob: r.blob, mime: r.blob.type, ts, warn, by}); (GBOX || (GBOX = new Map())).set(k, {ts, by, warn}); }
    else { await DB.put(k, {blob: r.blob, mime: r.blob.type, ts, by}); haveLocal.add(k); if (RECS) RECS.set(k, ts); keepStorage(); }
  } catch (e) {
    if (rec === r) rec = null;
    if (e && e.name === 'QuotaExceededError' || SAVEFAIL) { GLOST = true; S.guestLost = 1; save(); }
    if (view === 'guest' && ctx === me) { ctx.end = 1; render(); }
    return;
  }
  if (rec === r) rec = null; if (view !== 'guest' || ctx !== me) return;
  ctx.thx = 1; render();                              // a short thank-you fills the card, then the next card comes
  setTimeout(() => { if (view === 'guest' && ctx === me) { ctx.thx = 0; guestStep(); if (!$('modal')) render(); } }, 800);
}
/* The guest box (a device with a key for Dholuo): the super-helper listens to each recording. ✓ Keep moves it into
   np_audio with a new stamp (so it goes out with her next send, also when it was recorded before the last one) and its
   `by`; it never overwrites (an entry that has a recording by now offers only Listen and Remove). 🗑 asks first (#268).
   Nothing plays by itself here (#148). */
VIEWS.guestbox = app => {
  if (!guestBoxOn()) return go('helper');
  const back = `<button class="small-link" onclick="go('helper')">‹ Helpers</button>`;
  if (!GBOX) { app.innerHTML = back + '<div class="card"><div class="pic lg">⏳</div></div>'; guestScan().then(() => { if (view === 'guestbox') render(); }); return; }
  const rows = [...GBOX.entries()].sort((a, b) => a[1].ts - b[1].ts).map(([k, g]) => { const id = k.slice(0, k.lastIndexOf('|')), it = I(id), has = hasAudio(id, 'luo');
    return `<div class="ropt gbrow"><span class="pic sm">${it ? emo(it.pic, it) : '·'}</span><span class="rtx"><b class="luo">${esc(it ? luoOf(it) : id)}</b><small>${esc(it ? it.en : id)} · ${esc(g.by || GUEST_BY)}</small>${g.warn.length ? `<small class="rwarn">${esc(recWarnText(g.warn))}</small>` : ''}${has ? '<small class="ghas">There is a recording of this word already.</small>' : ''}
      <span class="gbb"><button class="btn sm alt" onclick="guestPlay('${k}')">▶ Listen</button>${has ? '' : `<button class="btn sm" onclick="guestBoxKeep('${k}')">✓ Keep</button>`}<button class="btn sm alt" onclick="guestBoxDrop('${k}')">🗑 Remove</button></span></span></div>`; });
  app.innerHTML = back + `<h2>🎙️ From guests</h2>` + (rows.length ? `<p class="note">Listen to each one. ✓ Keep: it goes out with your next Send, with the guest's name. 🗑 Remove: it never leaves this device.</p>` + rows.join('')
    : `<div class="card"><div class="pic lg">✅</div><p>Nothing left to listen to.</p></div>`) + `<button class="btn alt wide" onclick="go('helper')">‹ Helpers</button>`;
};
async function guestPlay(k) { stopSound(); try { const r = await GDB.get(k); if (r && r.blob) playBlob(r.blob); } catch (e) {} }
async function guestBoxKeep(k) {
  const id = k.slice(0, k.lastIndexOf('|'));
  if (hasAudio(id, 'luo')) return render();           // never overwrites
  let r = null; try { r = await GDB.get(k); } catch (e) {}
  if (!r || !r.blob) { await guestScan(); return render(); }
  const ts = stamp(); save();
  try { await DB.put(k, {blob: r.blob, mime: r.mime || r.blob.type, ts, by: r.by || GUEST_BY}); haveLocal.add(k); if (RECS) RECS.set(k, ts); keepStorage(); }
  catch (e) { const full = e && e.name === 'QuotaExceededError' || SAVEFAIL; toast(full ? 'Could not save: the phone is full. Make space, then tap ✓ Keep again.' : 'Could not save the recording', full ? 7000 : 0); return; }
  try { await GDB.del(k); } catch (e) {} if (GBOX) GBOX.delete(k);
  toast('Saved 🎙️ ✓'); if (view === 'guestbox') render();
}
async function guestBoxDrop(k) {
  if (!confirm(DEL_REC)) return;
  try { await GDB.del(k); } catch (e) {} if (GBOX) GBOX.delete(k);
  toast('Recording removed from this device'); if (view === 'guestbox') render();
}

/* ================= START ================= */
window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); deferredInstall = e; if (view === 'helper') render(); });
function installApp() { if (!deferredInstall) return; deferredInstall.prompt(); deferredInstall = null; render(); }
/* iPhone and iPad (#327): Apple gives a website no way to start the installation (no beforeinstallprompt), it is done by hand
   in Safari's menu. So the button of the other devices stands here too, and a tap opens the steps. Somo from the Home Screen
   has a storage of its own (WebKit, by design) and starts empty: what is not sent or waits in the guest box would stay
   behind in the browser, so the sheet asks for that first and shows the steps only when nothing waits. */
function isIOS() { const n = navigator; return /iPhone|iPad|iPod/.test(n.userAgent || '') || (n.platform === 'MacIntel' && n.maxTouchPoints > 0); }   // an iPad may say it is a Mac
function homeScreen() { return navigator.standalone === true || !!(window.matchMedia && matchMedia('(display-mode: standalone)').matches); }
function iosOn() { return isIOS() && !homeScreen(); }
const iosName = () => /iPhone|iPod/.test(navigator.userAgent || '') ? 'iPhone' : 'iPad';
function iosBtnH() { return iosOn() ? `<button class="btn alt wide iosb" onclick="iosInstall()">📲 Install on this ${iosName()}</button>` : ''; }
async function iosInstall() {
  const n = await unsentNum(); if (guestBoxOn()) await guestScan(); if (view !== 'helper' || $('modal')) return;
  const g = guestBoxOn() && GBOX ? GBOX.size : 0, top = `<div class="tt">Install on this ${iosName()}</div>`, later = ['Not now', 'closeModal()', 'alt'];
  if (g) return sheet(top + '<p><b>First listen to what your guests recorded.</b> The installed Somo starts empty: these recordings would stay behind in the browser.</p>', [[g + ' from guests: listen', "closeModal();go('guestbox')"], later]);
  if (n) return sheet(top + '<p><b>First send your work.</b> The installed Somo starts empty: what is not sent would stay behind in the browser.</p>', (CONFIG.sendUrl ? [['📤 Review and send', "closeModal();go('outbox')"]] : []).concat([later]));
  sheet(top + `<ol class="iosst"><li>In Safari, tap <b>•••</b> or the <b>three lines</b> beside the address.</li><li>Tap <b>Share</b>. (You see Share already? Start here.)</li><li>Scroll down and tap <b>Add to Home Screen</b>.</li><li>Tap <b>Add</b>. (Leave “Open as Web App” on.)</li></ol>
    <p class="note">Then always open Somo with the new icon. It starts empty: type your name again${S.sup ? ', and your super-helper key' : ''}.<br>Not in Safari? Open <b>${esc(location.host)}</b> there.</p>`, [['OK', 'closeModal()']]);
}
(async function init() {
  $('hlogo').src = LOGO; try { const l = document.createElement('link'); l.rel = 'icon'; l.href = LOGO; document.head.appendChild(l); } catch (e) {}
  view = S.profiles.length === 1 && P() ? 'home' : 'who'; render();
  try { (await DB.keys()).forEach(k => haveLocal.add(k)); } catch (e) {}
  try { if (/^https?:/.test(location.protocol)) { const r = await fetch('audio/manifest.json'); if (r.ok) { const m = await r.json(); hosted = {luo: m.luo || {}, en: m.en || {}}; } } } catch (e) {}
  try { offStart(); } catch (e) {}                                   // service worker and offline filling (#150)
  setTimeout(() => { initVoices(); if (view !== 'ses') render(); }, 800);
})();
