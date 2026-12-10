/* ================= HANDWRITING: same strokes as the font, so what children read is what they write ================= */
const HW_SW = 10.5, HW_GAP = 7;
function hwNums(s) { return s.split(',').map(Number); }
function hwSeg(seg, cur) {
  const k = seg[0], v = hwNums(seg.slice(1));
  if (k === 'L') return v.length === 4 ? [[v[0], v[1]], [v[2], v[3]]] : [cur, [v[0], v[1]]];
  if (k === 'P') { const o = []; for (let i = 0; i < v.length; i += 2) o.push([v[i], v[i + 1]]); return o; }
  if (k === 'D') return [[v[0], v[1]]];
  if (k === 'Q') { const o = []; for (let i = 0; i <= 24; i++) { const t = i / 24; o.push([(1 - t) ** 2 * v[0] + 2 * (1 - t) * t * v[2] + t * t * v[4], (1 - t) ** 2 * v[1] + 2 * (1 - t) * t * v[3] + t * t * v[5]]); } return o; }
  if (k === 'A') { const [cx, cy, rx, ry, a0, a1] = v, n = Math.max(2, Math.floor(Math.abs(a1 - a0) / 4)), o = [];
    for (let i = 0; i <= n; i++) { const a = (a0 + (a1 - a0) * i / n) * Math.PI / 180; o.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]); } return o; }
  return [];
}
function hwStroke(st) { let pts = []; st.split(' ').filter(Boolean).forEach(seg => { let p = hwSeg(seg, pts.length ? pts[pts.length - 1] : [0, 0]);
  if (pts.length && Math.hypot(pts[pts.length - 1][0] - p[0][0], pts[pts.length - 1][1] - p[0][1]) < .6) p = p.slice(1); pts = pts.concat(p); }); return pts; }
function hwParse(spec) { const p = spec.split('|'); return {w: +p[0], strokes: p.slice(1).filter(Boolean).map(hwStroke)}; }
const HW = {}; Object.keys(HAND).forEach(k => HW[k] = hwParse(HAND[k]));
Object.keys(SHAPES).forEach(k => { const g = hwParse(SHAPES[k].w + SHAPES[k].s); HW[k] = g; });
function hwLayout(text) {
  let x = 0; const strokes = [], glyphs = [];
  const add = (g, key) => { const ox = x + HW_GAP + HW_SW / 2; g.strokes.forEach(s => strokes.push(s.map(([a, b]) => [a + ox, b])));
    glyphs.push({ch: key, x0: ox, x1: ox + g.w}); x += g.w + HW_SW + 2 * HW_GAP; };
  if (HW[text] && text.length > 2) add(HW[text], text);
  else for (const ch of text) { if (ch === ' ') { x += 34; continue; } if (HW[ch]) add(HW[ch], ch); }
  return {strokes, w: x, glyphs};
}
function resample(pts, step) {
  if (pts.length < 2) return pts.slice(); const out = [pts[0]]; let rest = step;
  for (let i = 1; i < pts.length; i++) { let [x0, y0] = pts[i - 1]; const [x1, y1] = pts[i]; let d = Math.hypot(x1 - x0, y1 - y0);
    while (d >= rest) { const t = rest / d; x0 += (x1 - x0) * t; y0 += (y1 - y0) * t; out.push([x0, y0]); d -= rest; rest = step; } rest -= d; }
  const l = pts[pts.length - 1]; if (Math.hypot(out[out.length - 1][0] - l[0], out[out.length - 1][1] - l[1]) > step / 3) out.push(l);
  return out;
}
const near = (p, set, tol) => set.some(q => (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 <= tol * tol);
const coverage = (model, ink, tol) => model.length ? model.filter(p => near(p, ink, tol)).length / model.length : 0;
const precision = (ink, model, tol) => ink.length ? ink.filter(p => near(p, model, tol)).length / ink.length : 0;
const plen = a => a.reduce((t, p, i) => i ? t + Math.hypot(p[0] - a[i - 1][0], p[1] - a[i - 1][1]) : 0, 0);   // length of a line of points
const shoelace = pts => { let a = 0; for (let i = 0; i < pts.length; i++) { const p = pts[i], q = pts[(i + 1) % pts.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; };
/* #184: a closed stroke that crosses itself (today only the 8): its loops turn opposite ways, so the area it encloses
   nearly cancels (8: 6 % of the area of its box; o, 0, O, Q, the circle and the round parts of a b d g p q: 78 %; a
   triangle would have 50 %). Decided from the stroke, not from the character. */
const crossed = (pts, area) => { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return Math.abs(area) < .25 * (Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys)); };
const knot = s => s.length >= 6 && Math.hypot(s[0][0] - s[s.length - 1][0], s[0][1] - s[s.length - 1][1]) < 14 && crossed(s, shoelace(s));   // a closed stroke that crosses itself, as rightWay() sees it
const KNOT_LEN = .62;                          // #184: the share of such a stroke's length that must be drawn before it counts
function rightWay(model, ink, tol) {           // did the child start at the start and go the right way?
  const len = model.length; if (len < 6) return true;
  const s = model[0], e = model[len - 1], d0 = Math.hypot(ink[0][0] - s[0], ink[0][1] - s[1]);
  if (Math.hypot(s[0] - e[0], s[1] - e[1]) < 14) {           // a closed loop (o, a, 0): same turning direction, start near the start
    if (d0 >= tol * 2.6) return false;
    const am = shoelace(model), ai = shoelace(ink);
    if (!crossed(model, am)) return Math.abs(ai) < 60 || Math.sign(am) === Math.sign(ai);
    /* #184: in an 8 the sign of the area is the sign of the bigger loop, and in the model that is the lower one by a
       little: a child's 8 with the upper loop 20 % bigger was called wrong, and a piece of an 8 (a lift) nearly always.
       So here the direction is read as for an open stroke, from the order of the ink along the model (below). */
  }
  const idx = ink.map(p => { let b = 0, bd = 1e9; model.forEach((q, i) => { const d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2; if (d < bd) { bd = d; b = i; } }); return b; });
  const n = Math.max(1, Math.floor(idx.length / 4)), a = idx.slice(0, n).reduce((x, y) => x + y, 0) / n, b = idx.slice(-n).reduce((x, y) => x + y, 0) / n;
  return b >= a;
}

/* ---------- the writing board ---------- */
const TOL = 15, END_PX = 31.5;   // END_PX (#180): a stroke's ends may be missed by 5 mm on the screen (Android: 160 CSS px per inch)
const TAP_PX = 19;               // #181: ink shorter than 3 mm on the screen is a tap, not a stroke
const FADE_MS = 1000, CONT_PX = 50;   // #183: ink without effect fades in a second; a pen-down within 8 mm of its end goes on with it
function writer(box, ex, done) {
  const L = ex.shape ? hwLayout(ex.shape) : hwLayout(ex.text), lvl = ex.lvl, free = lvl === 3 || lvl === 'copy';
  const strokes = L.strokes.map(s => resample(s, 3));
  const pad = 16, lw = free ? Math.max(L.w + 60, 170) : L.w + 2 * pad;
  const x0 = free ? -(lw - L.w) / 2 : -pad, y0 = -16, lh = 182;
  const st = ex.st = ex.st || {cur: 0, ink: [], done: [], miss: 0, idle: 0, fails: 0, ok: false, overlay: false};
  const maxW = Math.min(ex.maxW || box.clientWidth || 360, 640), maxH = Math.min(ex.maxH || window.innerHeight * (ex.small ? .3 : .44), 380);   // maxW, maxH: #195
  const sc = Math.min(maxW / lw, maxH / lh), dpr = window.devicePixelRatio || 1;
  const cv = document.createElement('canvas'); cv.className = 'wcv'; cv.width = Math.round(lw * sc * dpr); cv.height = Math.round(lh * sc * dpr);
  cv.style.width = Math.round(lw * sc) + 'px'; cv.style.height = Math.round(lh * sc) + 'px'; box.innerHTML = ''; box.appendChild(cv);
  const g = cv.getContext('2d'); let anim = null, live = null;
  cv._map = (x, y) => [(x - x0) * sc, (y - y0) * sc]; cv._strokes = strokes;
  const T = () => g.setTransform(sc * dpr, 0, 0, sc * dpr, -x0 * sc * dpr, -y0 * sc * dpr);
  const line = (pts, w, col, dash) => { if (!pts.length) return; g.beginPath(); g.lineWidth = w; g.strokeStyle = col; g.lineCap = 'round'; g.lineJoin = 'round'; g.setLineDash(dash || []);
    g.moveTo(pts[0][0], pts[0][1]); if (pts.length === 1) g.lineTo(pts[0][0] + .01, pts[0][1]); pts.forEach(p => g.lineTo(p[0], p[1])); g.stroke(); g.setLineDash([]); };
  const dot = (p, r, col) => { g.beginPath(); g.fillStyle = col; g.arc(p[0], p[1], r, 0, 7); g.fill(); };
  const arrows = s => { g.fillStyle = '#e08a1e'; for (let i = 8; i < s.length - 3; i += 9) { const a = s[i], b = s[i + 2], ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
    g.save(); g.translate(a[0], a[1]); g.rotate(ang); g.beginPath(); g.moveTo(5, 0); g.lineTo(-3, -4.5); g.lineTo(-3, 4.5); g.closePath(); g.fill(); g.restore(); } };
  const shift = () => { if (!st.ink.length) return [0, 0]; const all = [].concat(...st.ink), m = [].concat(...strokes);
    if (lvl === 'copy') return [Math.min(...all.map(p => p[0])) - Math.min(...m.map(p => p[0])), 0];
    return [(Math.min(...all.map(p => p[0])) + Math.max(...all.map(p => p[0]))) / 2 - (Math.min(...m.map(p => p[0])) + Math.max(...m.map(p => p[0]))) / 2, 0]; };
  function paint(extra, clean) {
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); T();
    const X0 = x0, X1 = x0 + lw;
    [[0, '#a9c8e8', 1.4], [100, '#5d8fc9', 2.2], [150, '#a9c8e8', 1.4]].forEach(([y, c, w]) => line([[X0, y], [X1, y]], w, c));
    line([[X0, 50], [X1, 50]], 1.4, '#a9c8e8', [5, 5]);
    if (lvl === 1 || lvl === 0) { strokes.forEach(s => line(s, 24, '#f3ecda')); strokes.forEach(s => line(s, 2.4, '#c9bfa5', [2, 6])); }
    if (lvl === 2) strokes.forEach(s => line(s, 3.2, '#c9bfa5', [2, 6]));
    if (st.overlay) { const [dx] = shift(); strokes.forEach(s => line(s.map(p => [p[0] + dx, p[1]]), 20, 'rgba(19,138,64,.18)')); }
    /* #184: guided, the start dot, its number and the arrows of the stroke that is due are drawn above the green ink of
       the finished strokes (still under the try that waits, the live stroke and the replay). Before, they lay under it:
       where a stroke starts on the stroke before (the stem of u, the humps of n m h r, the round parts of b p, the bars
       of E F …) the child saw a green knob without a number and no arrow. The orange band stays under the ink.
       #274: the dots level too (its dot and number were still drawn first, so the same 26 stroke starts had no number).
       The arrows and the orange band stay guided-only. The demo (level 0) never has finished ink, so its picture is the same. */
    const due = !free && st.cur < strokes.length && !anim && strokes[st.cur], guided = lvl === 1;
    if (due && guided) line(due, 24, '#fde2b8');
    if (!clean) st.done.forEach(s => line(s, HW_SW, '#138a40'));
    if (due) { if (guided) arrows(due); dot(due[0], 8.5, '#138a40'); g.fillStyle = '#fff'; g.font = 'bold 11px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(st.cur + 1), due[0][0], due[0][1] + .5); }
    if (!clean) {
      // #183: ink without effect fades; while the finger is down again it is shown fully (the stroke goes on) or not at all
      g.globalAlpha = !st.fade ? 1 : live ? +goesOn(live[0]) : Math.max(0, 1 - (performance.now() - st.fade) / FADE_MS);
      if (g.globalAlpha) st.ink.forEach(s => line(s, HW_SW, st.ok ? '#138a40' : '#24508f'));
      g.globalAlpha = 1; }
    if (live) line(live, HW_SW, '#24508f');
    if (extra) extra();
  }
  function demo(from, to, then, clean) {
    cancelAnimationFrame(anim); const list = strokes.slice(from, to); let k = 0, t = 0, last = performance.now();
    const step = now => { t += (now - last) / 1000 * 140; last = now; const s = list[k]; let n = Math.max(1, Math.min(s.length, Math.floor(t / 3) + 1));
      paint(() => { list.slice(0, k).forEach(q => line(q, HW_SW, '#e08a1e')); line(s.slice(0, n), HW_SW, '#e08a1e'); dot(s[n - 1], 6.5, '#c9502c');
        list.forEach((q, i) => { if (i >= k) { dot(q[0], 7, i === k ? '#138a40' : '#9b937f'); g.fillStyle = '#fff'; g.font = 'bold 10px system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(from + i + 1), q[0][0], q[0][1] + .5); } }); }, clean);
      if (n >= s.length) { k++; t = -60; if (k >= list.length) { anim = null; setTimeout(() => { if (cv.isConnected) { paint(); if (then) then(); } }, 500); return; } }
      anim = requestAnimationFrame(step); };
    anim = requestAnimationFrame(step);
  }
  const P = e => { const r = cv.getBoundingClientRect(); return [x0 + (e.clientX - r.left) / sc, y0 + (e.clientY - r.top) / sc]; };
  /* #183: a traced stroke that did not count (no stroke accepted, no ✗) stayed on the board in blue, was judged together
     with the next try and turned green with it: two or three lines side by side shown as a correct letter. Now the ink
     of a pen-up that changed nothing fades out in a second (`st.fade` = when it began; no symbol, no sound) and is
     dropped when the next pen-down is lifted: the new try is judged on its own. Exception, a broken stroke goes on: a
     pen-down that starts within 8 mm on the screen of where the last one ended, and nearer to that end than to the start
     dot of the stroke that is due, keeps the old ink (shown fully again) and both pieces count together as before. The
     second condition is for round strokes (o, the round part of a d g q, 0, 8): a new try starts where the failed one
     ended. Decided from where the pointer that draws came down (`live[0]`, #181: the pen can change hands), so it is
     settled at the pen-up and only shown before. Only while tracing: at the free level and in "copy" the child writes
     several strokes before ✓. */
  function goesOn(p) { const l = st.ink[st.ink.length - 1], s = strokes[st.cur]; if (!l || !s) return false;
    const e = l[l.length - 1], d = Math.hypot(p[0] - e[0], p[1] - e[1]);
    return d <= CONT_PX / sc && d < Math.hypot(p[0] - s[0][0], p[1] - s[0][1]); }
  let fadeN = 0;
  function fadeRun() { const n = ++fadeN;   // repaints while the ink fades; a replay paints by itself, a finger that is down too
    const step = () => { if (n !== fadeN || !st.fade || live || !cv.isConnected) return; const more = performance.now() - st.fade < FADE_MS;
      if (!anim) paint(); if (more) requestAnimationFrame(step); };
    requestAnimationFrame(step); }
  /* #181: one finger draws. The pointer that came down holds the pen (`pid`) until it lifts; a second finger or the palm
     is ignored meanwhile (before, every pointer started a new stroke and the ink jumped between them). A pointer that has
     not moved 3 mm from where it came down may be a hand lying on the board: a new pointer takes the pen from it, the old
     one waits in `rest`, and the one that moves 3 mm first keeps the pen. Safety: a new first touch (`isPrimary`) of the
     same kind means the pointer with the pen is gone without a pen-up, so the board can never stay dead. */
  let pid = null, ptype = '', rest = {}, cut = false;
  // #89: a touch during a replay stops it, so a child who tries again at once sees their ink (👀 replays on request)
  cv.addEventListener('pointerdown', e => { if (lvl === 0 || st.ok) return; e.preventDefault();
    if (live && live.far && e.pointerId !== pid && !(e.isPrimary && e.pointerType === ptype)) return;
    if (anim) { cancelAnimationFrame(anim); anim = null; st.overlay = false; cut = true; } try { cv.setPointerCapture(e.pointerId); } catch (er) {}
    if (live && !live.far && e.pointerId !== pid) rest[pid] = live; pid = e.pointerId; ptype = e.pointerType; live = [P(e)]; paint(); });
  cv.addEventListener('pointermove', e => { const t = !live ? null : e.pointerId === pid ? live : !live.far && rest[e.pointerId]; if (!t) return;
    e.preventDefault(); const p = P(e), l = t[t.length - 1];
    if (Math.hypot(p[0] - l[0], p[1] - l[1]) > 1.2) { t.push(p); if (!t.far && Math.hypot(p[0] - t[0][0], p[1] - t[0][1]) >= TAP_PX / sc) { t.far = true; live = t; pid = e.pointerId; ptype = e.pointerType; }
      if (t === live) paint(); } });
  const up = e => { if (!live) return; if (e.pointerId !== pid) { delete rest[e.pointerId]; return; }
    const s = resample(live, 2), was = [st.cur, st.miss], stopped = cut, tap = !free && strokes[st.cur].length > 1 && plen(live) < TAP_PX / sc;
    if (!free && st.fade) { if (!goesOn(live[0])) st.ink = []; st.fade = 0; }           // #183: a new try is judged on its own, a broken stroke goes on
    live = null; pid = null; rest = {}; cut = false; if (tap) s.tap = 1; st.ink.push(s); check();
    if (!tap) st.taps = 0;                                                                // a stroke: the child is drawing
    if (!free && !st.ok && st.cur === was[0] && st.miss === was[1]) {                     // nothing happened
      if (!tap) { st.idle = (st.idle || 0) + 1; if (st.idle >= 3) showNext(); }           // #180: three strokes without effect show ▶
      /* #181 D: a child who taps has not tried to draw yet: three taps get the replay of the stroke that is due (no ✗, no
         miss, the taps' ink goes), not ▶. ▶ comes with the second such replay, so a child who goes on tapping is never
         stuck. A tap that stopped a running replay is not counted. Only while a line is due: a dot is made with a tap. */
      else if (!stopped && (st.taps = (st.taps || 0) + 1) >= 3) { st.taps = 0; st.ink = st.ink.filter(q => !q.tap); demo(st.cur, st.cur + 1);
        if ((st.reps = (st.reps || 0) + 1) >= 2) showNext(); }
      if (st.ink.length) { st.fade = performance.now(); fadeRun(); } }                    // #183: the ink that changed nothing fades
    paint(); };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); cv._replay = () => !!anim;
  function finish(ok) { st.ok = true; paint(); beep(true); setTimeout(() => { if (cv.isConnected) done(ok); }, 700); }
  function check() {
    if (free) {
      const [dx] = shift(), m = [].concat(...strokes).map(p => [p[0] + dx, p[1]]), ink = [].concat(...st.ink);
      if (lvl === 3 && coverage(m, ink, TOL * 1.25) >= .82 && precision(ink, m, TOL * 1.6) >= .75 && allEnds(dx, ink, TOL * 1.25)) finish(st.fails === 0);
      showCheck(); return;
    }
    const s = strokes[st.cur], tol = lvl === 1 ? TOL * 1.15 : TOL; let r = judge(st.ink, tol);
    /* #181: ink on the stroke just accepted belongs to that stroke. A stroke counts at 80 %, so after a lift in the middle
       of it (a scratched screen, a child that hesitates) the rest was judged as the next stroke and got the ✗. Only where
       a ✗ would follow: the first pen-downs since the last accepted stroke that lie on it (precision as below, tol * 1.8)
       join the accepted ink without a sound, as far as the ink after them is then no ✗. They are not judged again with the
       next stroke either. Ink that has the shape of the stroke that is due (that one drawn the wrong way keeps its ✗) joins
       only if it goes on within 5 mm of where the accepted ink stopped: the rest of the round part of an "a" runs up along
       its stem. */
    if (r < 0 && st.cur) { const prev = [].concat(...strokes.slice(st.cur - (st.acc || 1), st.cur)),
        due = q => s.length > 1 && coverage(s, q, tol) >= .8 && ends(s, q, endTol(tol)) && precision(q, s, tol * 1.8) >= .8;
      let end = (st.done[st.done.length - 1] || []).slice(-1);
      for (let j = 1; j <= st.ink.length; j++) { const q = st.ink[j - 1];
        if (precision(q, prev, tol * 1.8) < .8 || due(q) && !near(q[0], end, END_PX / sc)) break;
        end = q.slice(-1); if ((r = judge(st.ink.slice(j), tol)) >= 0) { st.done.push(...st.ink.splice(0, j)); break; } } }
    if (r < 0) wrong(); else if (r) acceptStroke(r);
  }
  function judge(list, tol) {   // the pen-downs in `list` for the stroke that is due: -1 = ✗, 0 = nothing yet, k = the next k strokes count
    const s = strokes[st.cur], ink = [].concat(...list);
    if (s.length === 1) return !ink.length ? 0 : near(s[0], ink, tol * 1.4) ? 1 : precision(ink, s, tol * 2) < .5 ? -1 : 0;
    // how many of the next strokes does the ink cover? (children often write "a" in one go, without lifting)
    const drawn = list.reduce((t, q) => t + plen(q), 0);
    /* #184: a piece of an 8 is not the 8 yet. Its loops are small against the tolerance, so the first half of the stroke
       already "covers" 80 % of it; until #184 the direction rule happened to call such a piece wrong (up to 60 % of the
       stroke, it counted from 65 %). Now that a piece is no longer wrong (a lift), a stroke that crosses itself counts only
       when at least 62 % of its length was drawn (`KNOT_LEN`); less is nothing yet (no ✗), and the rest may follow. About
       the limit there was before, not a stricter one: an 8 drawn smaller is accepted down to 65 % of its size (guided;
       dots 70 %: coverage), as it was. */
    const whole = !knot(s) || drawn >= KNOT_LEN * plen(s);
    let k = 0, need = 0;
    while (st.cur + k < strokes.length && strokes[st.cur + k].length > 1 && coverage(strokes[st.cur + k], ink, tol) >= .8 && ends(strokes[st.cur + k], ink, k && !along(strokes[st.cur + k], ink, tol) ? tol : endTol(tol)) &&
      (k === 0 ? whole : drawn >= .8 * (need + plen(strokes[st.cur + k])))) { need += plen(strokes[st.cur + k]); k++; }   // a later stroke counts only if it was really drawn too
    const target = [].concat(...strokes.slice(st.cur, st.cur + Math.max(k, 1)));
    if (!k) return ink.length > 6 && precision(ink, s, tol * 1.8) < .55 ? -1 : 0;
    if (precision(ink, target, tol * 1.8) < .8) return -1;          // the letter, but with scribbles beyond it
    let ok = 0; while (ok < k && wayOk(strokes[st.cur + ok], ok, tol, list)) ok++;   // a later stroke the wrong way round does not count (yet)
    return !ok && st.miss < 2 ? -1 : ok || k;
  }
  /* #84: one movement may cover several strokes (m, r, M without lifting), so each stroke is judged on its own part of the
     ink: from where the ink is at the stroke's start to where it is at its end, covering the stroke on the way.
     Not found that way, but backwards: the wrong way. Neither (e.g. split over two pen-downs): the first stroke is judged
     on the first pen-down, as before, later ones count as fine. */
  function wayOk(s, j, tol, list) {
    /* #194: a later stroke that counts only through the wider ends is looked for with them (`et`). Otherwise its ink is
       not near its ends, neither way is found, and the whole movement drawn backwards from 4 mm beside its start counts. */
    const et = j && !ends(s, [].concat(...list), tol) ? endTol(tol) : tol;
    for (const q of list) { const seg = span(s, q, tol, et); if (seg) return rightWay(s, seg, tol); }
    if (s.length >= 6 && list.some(q => span(s.slice().reverse(), q, tol, et))) return false;
    return j ? true : rightWay(s, list[0], tol); }
  function span(s, ink, tol, et) {   // the ink from a point near (et) the start of s to a later point near its end that covers s
    const runs = p => { const o = []; ink.forEach((x, i) => { if (!near(x, [p], et)) return; if (i && near(ink[i - 1], [p], et)) o[o.length - 1][1] = i; else o.push([i, i]); }); return o; };
    const a = runs(s[0]), b = runs(s[s.length - 1]);
    for (const [i] of a) for (const [, k] of b) if (k > i && coverage(s, ink.slice(i, k + 1), tol) >= .8) return ink.slice(i, k + 1);
    return null; }
  // a stroke only counts if the ink reaches its start and its end: an "o" covers most of the stem of an "a", but not its foot
  function ends(s, ink, tol) { return near(s[0], ink, tol) && near(s[s.length - 1], ink, tol); }
  /* #180: a finger is off in millimetres, not in model units: on a small board (a word, a 320 px screen) the tolerance was
     under 2 mm and a correct stroke got no reaction at all. So the ends may be missed by at least 5 mm on the screen.
     Only the end rule, and while tracing only for the stroke that is due (and, #194, a further stroke the ink runs along):
     with the wider ends on every further stroke of the same movement, the stem of a "t" drawn a little too long would
     also count as its crossbar. */
  function endTol(tol) { return Math.max(tol, END_PX / sc); }
  /* #194: a further stroke of the same movement ("m", "n", "a" without lifting) gets the 5 mm at its ends too, but only
     when the ink really runs along it: every ink point marks the stroke point nearest to it (if within tol), and at least
     60 % of the stroke's points are marked. The stem of a "t" drawn too long only crosses the crossbar: all its points
     mark the few stroke points in the middle, so the crossbar keeps the narrow ends. */
  function along(s, ink, tol) { const met = new Set();
    ink.forEach(p => { let b = 0, bd = 1e9; s.forEach((q, i) => { const d = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2; if (d < bd) { bd = d; b = i; } }); if (bd <= tol * tol) met.add(b); });
    return met.size >= .6 * s.length; }
  function allEnds(dx, ink, tol) { return strokes.every(s => s.length === 1 || ends(s.map(p => [p[0] + dx, p[1]]), ink, endTol(tol))); }
  function acceptStroke(k) { st.done.push(...st.ink); st.ink = []; st.cur += k; st.acc = k; st.idle = st.taps = st.reps = 0; beep(true);
    if (st.cur >= strokes.length) { st.ink = st.done; st.done = []; finish(st.miss === 0); } }
  /* never stuck: ▶ goes on. A writing screen shows its `.wnext`. #212: a letter introduction has none, its ▶ stands below
     the card from the start, and with a digraph on a low, narrow window (#195) that is below the window: there the way
     out brings ▶ into view, the same scrolling as after a finished tracing (`introDone()`), but without the pulse, which
     stays the sign of a finished tracing. Once per board (`st.out`), as `.wnext` appears once: after the scrolling the
     upper part of the board is above the window, and a child who scrolls back to try again keeps the page where it is. */
  function showNext() { const nb = box.parentNode && box.parentNode.querySelector('.wnext'); if (nb) nb.style.display = 'block';
    else if (cv.isConnected && !st.out) { st.out = 1; goInView(); } }
  function wrong() { st.miss++; st.ink = []; beep(false); demo(st.cur, st.cur + 1); if (st.miss >= 3) showNext(); }
  function showCheck() { const b = box.parentNode && box.parentNode.querySelector('.wchk'); if (b) b.style.visibility = st.ink.length && !st.ok ? 'visible' : 'hidden'; }
  const api = {
    demo: () => { if (st.ok) return; if (free) { st.overlay = true; demo(0, strokes.length, () => { st.overlay = false; paint(); }, true); } else demo(0, strokes.length, null, true); },
    clear: () => { if (st.ok) return; cancelAnimationFrame(anim); anim = null; st.ink = []; st.done = []; st.cur = 0; st.fade = 0; paint(); showCheck(); },
    check: () => {
      if (!st.ink.length || st.ok) return;
      if (lvl === 'copy') { st.overlay = true; paint(); finish(true); return; }
      const [dx] = shift(), m = [].concat(...strokes).map(p => [p[0] + dx, p[1]]), ink = [].concat(...st.ink);
      if (coverage(m, ink, TOL * 1.35) >= .7 && precision(ink, m, TOL * 1.7) >= .68 && allEnds(dx, ink, TOL * 1.35)) return finish(st.fails === 0);
      st.fails++; beep(false); st.overlay = true; paint();
      if (st.fails >= 2) { const nb = box.parentNode.querySelector('.wnext'); if (nb) nb.style.display = 'block'; }
      setTimeout(() => { if (!cv.isConnected || st.ok) return; st.ink = []; demo(0, strokes.length, () => { st.overlay = false; paint(); showCheck(); }); }, 900);
    }
  };
  paint(); showCheck(); if (st.fade) fadeRun();   // #183: drawn again (another copy saved, quick edit) while ink fades
  if (lvl === 0) setTimeout(() => cv.isConnected && demo(0, strokes.length), 300);
  else if (lvl === 1 && !st.ink.length && !st.done.length && !ex.noDemo) setTimeout(() => cv.isConnected && demo(0, strokes.length), 250);
  return api;
}
let WR = null;

/* ---------- helpers for the course ---------- */
const isV = g => VOWELS.includes(g);
function syllab(w) { const g = LG(w), out = []; let cur = '';
  for (let i = 0; i < g.length; i++) { cur += g[i]; if (isV(g[i]) && i + 1 < g.length && !isV(g[i + 1])) { let j = i + 1; while (j < g.length && !isV(g[j])) j++; if (j < g.length) { out.push(cur); cur = ''; } } }
  if (cur) out.push(cur); return out; }
/* syllable tiles for a word, or null. A tile may start with two consonants only if they are a prenasalised stop (mb, nd, nj)
   or a consonant + w/y (kwa, chwo, ywe). Other clusters were never taught as a unit (mtoka → mto|ka, kudni → ku|dni),
   so such words get letter tiles instead (#24). */
function sylTiles(w) { const sy = syllab(w);
  return sy.length >= 2 && sy.every(p => { const g = LG(p); return g.length < 2 || isV(g[0]) || isV(g[1]) || g[1] === 'w' || g[1] === 'y' || ['mb', 'nd', 'nj'].includes(g[0] + g[1]); }) ? sy : null; }
/* a sure Dholuo word the child can read with the letters in K (a Set) */
const decodable = (it, K) => { const l = luoOf(it); return !!l && !!(it.sure || S.edits[it.id]) && /^[a-z']+$/i.test(l) && l.length <= 9 && it.topic !== 'cvc' && LG(l).every(g => K.has(g)); };
/* Issue #25: a picture every small child names with this one Dholuo word. Only such pictures are used where a child
   reads a word or hears a first sound and taps the picture (letter lessons, reviews, games, reading check).
   Out: decoration pictures (~), the topics in KID_OFF (digits, small words, time, maths, computer) and every picture shared
   by words with different Dholuo names (🧹 oywech/yweyo; words of those topics do not count, a stage-B child never meets them) – computed, so it stays right when the data or a helper's
   correction changes. The data flag "nokid" (issue #117: children name the picture differently, e.g. 🐃 a cow) leaves a word out
   by hand; the data flag "kid" (set only by the Dholuo super-helper, data_words.js) overrides both. */
const KID_OFF = ['num', 'gram', 'time', 'math', 'tech'];
function sharedPics() {
  const m = {}; KIND.w.forEach(it => { const l = luoOf(it).trim().toLowerCase(); if (it.picOk && l && !KID_OFF.includes(it.topic)) (m[it.pic] = m[it.pic] || new Set()).add(l); });
  return new Set(Object.keys(m).filter(p => m[p].size > 1));
}
const kidPic = (it, shared) => !!it && it.picOk && (!!it.kid || (!it.nokid && !KID_OFF.includes(it.topic) && !(shared || sharedPics()).has(it.pic)));
function decWords(known, pics) {
  const K = new Set(known), sh = pics && sharedPics();
  return KIND.w.filter(it => (!pics || kidPic(it, sh)) && decodable(it, K)).filter((it, i, a) => a.findIndex(x => luoOf(x) === luoOf(it)) === i);
}
const sylItem = s => I('syl_' + slug(s));
const lsound = l => isV(l) ? sylItem(l) : sylItem(l + 'a');
const canSyl = () => canLuo(sylItem('ma'));
const H = (s, cls) => `<span class="hand ${cls || ''}">${esc(s)}</span>`;
function hiFirst(word, l) { const w = String(word), k = w.toLowerCase().indexOf(l); return k < 0 ? esc(w) : esc(w.slice(0, k)) + '<b class="hlt">' + esc(w.slice(k, k + l.length)) + '</b>' + esc(w.slice(k + l.length)); }
const W = (text, lvl, o) => Object.assign({t: 'write', text, lvl}, o || {});

/* ---------- lesson builders ---------- */
function pwSession(u) { const q = []; u.shapes.forEach(s => { q.push({t: 'write', shape: s, text: s, lvl: 1}); q.push({t: 'write', shape: s, text: s, lvl: 2, noDemo: true}); }); return q; }
function firstSound(l, n) {
  const sh = sharedPics(), kw = I(KEYW[l]), all = [kw].concat(decWords(LIT_SEQ, true), KIND.w.filter(it => it.sure && /^[a-z']+$/i.test(luoOf(it)))).filter((it, i, a) => it && kidPic(it, sh) && !['pl', 'cvc', 'tr'].includes(it.topic) && a.indexOf(it) === i);   // cvc/tr: English reading copies, the same Dholuo word with another picture (#117)
  const yes = [kw].filter(x => x && kidPic(x, sh) && LG(luoOf(x))[0] === l).concat(shuffle(all.filter(it => LG(luoOf(it))[0] === l))).filter((x, i, a) => a.indexOf(x) === i),
    no = shuffle(all.filter(it => LG(luoOf(it))[0] !== l && LG(luoOf(it))[0] !== (LOOKALIKE[l] || '')[0])).filter((x, i, a) => a.findIndex(y => y.pic === x.pic) === i);   // distinct items and pictures
  const used = new Set();   // other pictures in each task; no two look-alike pictures in one task (#116)
  return yes.slice(0, n).map(it => { const o = [it];
    for (const x of no) { if (o.length >= 3) break; if (used.has(x) || x.pic === it.pic || o.some(y => lookAlike(x, y))) continue; o.push(x); used.add(x); }
    return {t: 'ch', kind: 'first', l, it, opts: shuffle(o), ans: it.id}; }).filter(e => e.opts.length >= 2);
}
function findEx(l, known) {
  const look = (LOOKALIKE[l] || '').match(/ng'|ng|ny|ch|dh|th|[a-z]/g) || [], pool = shuffle(look.concat(known.filter(k => k !== l)));
  const others = []; for (let i = 0; others.length < 8; i++) others.push(pool.length ? pool[i % pool.length] : 'o');
  return {t: 'find', l, cells: shuffle([l, l, l, l].concat(others))};
}
/* #161: each word is read first (n>p: the word alone, silent until the answer), then shown and heard (meet), then built
   (arr). The first reading is marked `first`: a wrong answer there costs no star (exDone), it is still re-asked and missed */
function wordDrills(words, q, n, pics) {   // pics: the pictures to choose from (default: the words themselves)
  shuffle(words).slice(0, n).forEach((it, i) => {
    q.push(Object.assign(pk(it, 'n>p', pics || words, 3, 1), {first: true}));
    q.push({t: 'meet', it, read: true});
    const sy = sylTiles(luoOf(it));
    if (sy && i % 2 === 0) q.push({t: 'arr', it, lang: 'luo', spell: true, parts: sy, extra: 'syl', known: words.known});
    else if (LG(luoOf(it)).length >= 2) q.push(Object.assign(arrSpell(it, 'luo'), {known: words.known}));
  });
}
/* hear a syllable, tap it (#160): the choices are only syllables made of letters the child knows, never filled up from
   other syllables (min(4, their number)); fewer than 2 → no such task (lesson m keeps only its blend task).
   A letter with one syllable only (lesson o: mo) is not asked again with the same cards: once the lesson has asked
   it, the other known syllables are asked (ma), so the child has to listen (#169) */
function sylPicks(l, cons, vow, n, q) {
  if (!canSyl() || !cons.length || !vow.length) return;
  const sy = [].concat(...cons.map(c => vow.map(v => sylItem(c + v)))).filter(Boolean);
  if (sy.length < 2) return;
  let own = sy.filter(s => LG(s.luo).includes(l));
  if (own.length === 1 && q.some(ex => ex.t === 'pick' && ex.mode === 'la>n' && ex.it === own[0])) own = sy.filter(s => s !== own[0]);
  shuffle(own).slice(0, n).forEach(s => q.push(Object.assign(pk(s, 'la>n', sy, Math.min(4, sy.length)), {only: true})));
}
/* #288 (decided by Philipp, 10 Dec 2026): a word a child traces at the dots level has at most four characters, counted with
   luoOf(it).length (the apostrophe of ng' counts). On the word board the letters of a five-character word are 5 to 9 mm high,
   one stroke often counts for two and the next, drawn correctly, gets the ✗. Back to five with the bigger word board (#81). */
const TRACE_MAX = 4;
function letterSession(u) {
  const l = u.l, known = u.known, q = [], vow = known.filter(isV), cons = known.filter(k => !isV(k));
  q.push({t: 'lintro', l, u});
  firstSound(l, 2).forEach(e => q.push(Object.assign(e, {lt: ltId(l)})));
  q.push(W(l, 1, {noDemo: true}));
  q.push(Object.assign(findEx(l, known), {lt: ltId(l)}));
  q.push(W(l, 2));
  if (!isV(l) && vow.length) q.push({t: 'blend', c: l, vs: vow});
  else if (isV(l) && cons.length) q.push({t: 'blend', c: cons[cons.length - 1], vs: vow});
  sylPicks(l, cons, vow, 3, q);
  q.push(W(l, 3, {lt: ltId(l)}));
  const words = decWords(known, true).filter(it => LG(luoOf(it)).includes(l)); words.known = known;
  words.sort((a, b) => luoOf(a).length - luoOf(b).length);
  if (words.length >= 3) wordDrills(words, q, 4);
  else {   // #25: fewer than 3 clear picture words. Never a bad picture: the few words keep their drills, but the other
           // pictures to choose from are clear ones too (they are only looked at, not read); and tasks without a picture
    const sh = sharedPics(), clear = shuffle(KIND.w.filter(it => kidPic(it, sh) && it.topic !== 'pl' && luoOf(it))).filter((x, i, a) => a.findIndex(y => y.pic === x.pic) === i);
    if (words.length) wordDrills(words, q, 4, words.concat(clear.slice(0, 6)));
    q.push(Object.assign(findEx(l, known), {lt: ltId(l)}));
    sylPicks(l, cons, vow, 2, q);
  }
  const syl = isV(l) ? (cons.length ? cons[cons.length - 1] + l : null) : (vow.length ? l + vow[vow.length - 1] : null);
  if (syl) q.push(W(syl, 2));
  // #288: the word to trace has at most four characters (TRACE_MAX): on the small word board five-character words fail too often
  const short = words.filter(it => luoOf(it).length <= TRACE_MAX)[0]; if (short) q.push(W(luoOf(short), 2, {it: short}));
  return q;
}
function tfFrom(ids, n, lang, known) {   // known (Dholuo only): show only sentences the child can read with these letters
  const K = known && new Set(known.concat("'")), its = ids.map(I).filter(it => it && I(it.noun) && I(it.noun).picOk && (lang === 'en' ? it.en : luoOf(it)) && (!K || LG(luoOf(it)).every(g => K.has(g)))), q = [];
  shuffle(its).slice(0, n).forEach(it => { const noun = I(it.noun), truth = Math.random() < .5, other = shuffle(its.filter(x => I(x.noun).pic !== noun.pic))[0];
    q.push({t: 'tf', text: lang === 'en' ? it.en : luoOf(it), pic: truth || !other ? noun.pic : I(other.noun).pic, truth: truth || !other, lang, sayIt: it}); });
  return q;
}
const tfLuo = (n, lower, known) => tfFrom(GEN.this.concat(GEN.see, GEN.have), n, 'luo', known).map(e => lower ? Object.assign(e, {text: e.text.charAt(0).toLowerCase() + e.text.slice(1)}) : e);
function reviewLit(u) {
  const q = [], known = u.known, fresh = u.fresh, words = decWords(known, true); words.known = known;
  fresh.forEach(l => q.push(Object.assign(findEx(l, known), {lt: ltId(l)})));
  fresh.forEach(l => q.push(W(l, 3, {lt: ltId(l)})));
  const fw = shuffle(words.filter(it => LG(luoOf(it)).some(g => fresh.includes(g)))).concat(shuffle(words)).filter((x, i, a) => a.indexOf(x) === i).slice(0, 8);
  if (fw.length >= 3) {   // #25: picture tasks only with at least 3 clear picture words, otherwise the syllables below
    fw.slice(0, 4).forEach(it => q.push(pk(it, 'n>p', fw, Math.max(3, Math.min(4, fw.length)), 1)));
    fw.slice(0, 4).forEach(it => q.push(pk(it, 'p>n', fw, Math.max(2, Math.min(4, fw.length)), 1)));
    fw.filter(it => sylTiles(luoOf(it))).slice(0, 2).forEach(it => q.push({t: 'arr', it, lang: 'luo', spell: true, parts: sylTiles(luoOf(it)), extra: 'syl', known}));
    fw.slice(0, 2).forEach(it => q.push({t: 'kb', it, keys: known}));
    // #288: the word to trace has at most four characters; the word to copy freely (not judged) keeps five and is never the traced word
    const tr = fw.find(it => luoOf(it).length <= TRACE_MAX), cp = fw.find(it => it !== tr && luoOf(it).length <= 5);
    if (tr) q.push(W(luoOf(tr), 2, {it: tr})); if (cp) q.push(W(luoOf(cp), 'copy', {it: cp}));
  }
  const vow = known.filter(isV), cons = known.filter(k => !isV(k));
  if (fw.length < 4 && cons.length && vow.length) { shuffle(fresh).forEach(l => q.push(W(isV(l) ? cons[0] + l : l + vow[0], 2))); }
  if (['m', 'a', 'e', 'n'].every(x => known.includes(x)) && known.includes('o')) tfLuo(3, true, known).forEach(e => q.push(e));
  return q;
}
function capSession(u) {
  const q = [];
  u.letters.forEach(C => { q.push(W(C, 1)); q.push(W(C, 2, {noDemo: true})); });
  shuffle(u.letters).forEach(C => q.push({t: 'ch', kind: 'cap', prompt: H(C, 'xl'), opts: shuffle([C.toLowerCase()].concat(shuffle('abdeghmnqrty'.split('').filter(x => x !== C.toLowerCase())).slice(0, 3))).map(v => ({v, h: H(v, 'lg')})), ans: C.toLowerCase()}));
  shuffle(u.letters).slice(0, 3).forEach(C => { const nm = NAMES[C], others = shuffle(Object.values(NAMES).filter(x => x[0] !== C)).slice(0, 2);
    q.push({t: 'ch', kind: 'name', prompt: H(C, 'xl'), opts: shuffle([nm].concat(others)).map(v => ({v, h: H(v, 'md')})), ans: nm, sayIt: I('name_' + C.toLowerCase())}); });
  // #182: no screen here to trace a whole name (was W(NAMES[u.letters[0]], 2)): the board is scaled to the width of the name,
  // so its letters are smaller than a child's finger and nearly every try failed. It comes back when the board for words
  // and names is bigger (after the trip).
  q.push(W(u.letters.map(c => c + c.toLowerCase()).slice(0, 2).join(' '), 3));
  return q;
}
function numSession(u) {
  const q = [];
  u.digits.forEach(d => { q.push(W(d, 1)); q.push(W(d, 2, {noDemo: true})); });
  shuffle(u.digits.concat(u.digits)).slice(0, 6).forEach(d => { const n = +d, pic = COUNT_PICS[Math.floor(Math.random() * COUNT_PICS.length)];
    q.push({t: 'ch', kind: 'count', prompt: `<div class="cnt">${n ? emo(pic).repeat(n) : '<span class="zero">∅</span>'}</div>`, opts: shuffle([d].concat(shuffle('0123456789'.split('').filter(x => x !== d)).slice(0, 3))).map(v => ({v, h: H(v, 'lg')})), ans: d, num: n}); });
  shuffle(u.digits).slice(0, 2).forEach(d => q.push(W(d, 3)));
  return q;
}
function fluencySession(u) {
  const q = [], words = decWords(LIT_SEQ, true), dig = shuffle(words.filter(it => /ch|dh|th|ny|ng/.test(luoOf(it))));
  tfLuo(6).forEach(e => q.push(e));
  dig.slice(0, 4).forEach(it => q.push(pk(it, 'n>p', words, 4, 1)));
  dig.slice(4, 6).forEach(it => q.push({t: 'kb', it, keys: LIT_SEQ}));
  const s = shuffle(['Ma en ot.', 'Aneno guok.', 'An gi buk.', 'Mama tedo rech.', 'Ma en diel.'])[0]; q.push(W(s, 'copy'));
  tfLuo(3).forEach(e => q.push(e));
  return q;
}
function engLetterSession(u) {
  const q = [], its = u.letters.map(c => I('abc_' + c));
  its.forEach(it => { q.push({t: 'eintro', it}); q.push(W(it.letter, 2, {noDemo: true, eng: true})); q.push(W(it.letter.toUpperCase(), 2, {noDemo: true, eng: true})); });
  its.forEach(it => q.push(Object.assign(findEx(it.letter, 'abcdefghijklmnopqrstuvwxyz'.split('')), {lang: 'en'})));   // English letters: a tap stays silent (#30)
  shuffle(its).forEach(it => q.push(pk(it, 'a>l', KIND.abc)));
  shuffle(its).forEach(it => q.push(pk(it, 'p>t', KIND.abc)));
  its.forEach(it => q.push(W(it.letter, 3, {eng: true})));
  return q;
}
function cvcSession(u) {
  const q = [], its = u.ids.map(I);
  grp(its, 3).forEach(g => { g.forEach(it => q.push({t: 'meet', it})); shuffle(g).forEach(it => q.push(Object.assign(pk(it, 't>p', its), {silent: true}))); });
  shuffle(its).slice(0, 5).forEach(it => q.push(pk(it, 'a>t', its)));
  shuffle(its).slice(0, 3).forEach(it => q.push(arrSpell(it, 'en')));
  shuffle(its).slice(0, 2).forEach(it => q.push(W(it.en, 2, {it})));
  return q;
}
function swSession(u) {
  const q = [], its = u.ids.map(I), nouns = [].concat(...CVC.map(g => g.ids)).map(I);
  its.forEach(it => q.push({t: 'meet', it}));
  shuffle(its).forEach(it => q.push(pk(it, 'a>t', its)));
  tfFrom(u.sw.tf, 6, 'en').forEach(e => q.push(e));
  const ex = nouns[Math.floor(Math.random() * nouns.length)]; q.push(W(u.sw.pat[0].replace('#', ex.en), 'copy'));
  return q;
}

/* ---------- new exercise screens ---------- */
/* #195: where ▶ is below the window (a digraph on a low, narrow window), the finished tracing brings it into view */
function introDone() { const b = goInView(); if (b) b.classList.add('pulse'); }
function chMark(ex, i, k) { ex.st.nm = i; ex.st.nk = k; document.querySelectorAll('#exb .opts .opt').forEach((b, j) => b.classList.toggle('sel', j === i)); }
const CH_WAIT = 800;       // first sound: so long after the answer the pictures ignore taps (a quick second tap, as in #31, would replace the answer's word)
function chWord(ex, i) {   // first sound, after the answer: the picture's word; the mark lights up for a moment where the word begins with the letter
  const it = ex.opts[i], b = document.querySelectorAll('#exb .opts .opt')[i], h = b && b.querySelector('.under > .hlt:first-child');
  /* only a mark at the start of the word: hiFirst() also marks the letter inside a wrong picture's word (the last a of
     Kenya), and a flash there would show a first sound that is none */
  if (h && !h.previousSibling) { h.classList.remove('fl'); void h.offsetWidth; h.classList.add('fl'); }
  stopSound(); if (hasLuo(it)) { ++spk; sayLuo(it); } }
Object.assign(EX, {
  write(ex, el) {
    const label = ex.shape ? `<div class="pic md">${SHAPES[ex.shape].e}</div>` : `<div class="wlab">${H(ex.text, ex.text.length > 4 ? 'md' : 'lg')}${ex.it ? ' ' + picH(ex.it, 'sm') : ''}</div>`;
    const free = ex.lvl === 3 || ex.lvl === 'copy', said = ex.it || ex.eng || /^[A-Z]$/.test(ex.text || '') || (ex.text && I('name_' + ex.text.charAt(0).toLowerCase()) && I('name_' + ex.text.charAt(0).toLowerCase()).en === ex.text) || (ex.text && ex.text.length <= 3 && /^[a-z']+$/.test(ex.text) && sylItem(ex.text));
    el.innerHTML = `<div class="card wcard">${free || ex.lvl === 2 ? label : ''}<div class="wbox"></div>
      <div class="wtools"><button class="wt" onclick="WR&&WR.demo()" aria-label="Show me">${icon('show', '👀')}</button><button class="wt" onclick="WR&&WR.clear()" aria-label="Clear">↺</button>
      ${said ? `<button class="wt" onclick="X.wsay()">${icon('listen', '🔊')}</button>` : ''}${free ? `<button class="wt wchk" onclick="WR&&WR.check()">✓</button>` : ''}</div>
      <button class="skip wnext" style="display:none" onclick="exDone(true,false)">${icon('next', '▶')}</button></div>`;
    WR = writer(el.querySelector('.wbox'), ex, ok => exDone(ok, ex.lvl === 3 ? true : false));
    if (said && ses.fresh) X.wsay();
  },
  lintro(ex, el) {
    const l = ex.l, kw = I(KEYW[l]), u = ex.u, vow = u.known.filter(isV), cons = u.known.filter(k => !isV(k));
    const syl = isV(l) ? cons.slice(-3).map(c => c + l) : vow.map(v => l + v);
    /* #195: on a window lower than 700 px the board got 30 % of the height: a letter 7 mm high, and ▶ below the window.
       There the board stands on the left, as tall as the window allows (208 px are the bar above, the card's padding, ▶
       and 16 px below it; never less than the 30 % it had), and the key word and the syllables on the right (at least
       118 px: two syllable buttons; 150 = that, the card's padding and the gap). A digraph needs the width: it takes the
       arrangement that gives the bigger letter, on a narrow window the board above with 44 % of the height like the
       normal board. From 700 px on a digraph keeps the board above with 30 % of the height.
       #259: a single letter did so too, and was smaller just above 700 px than just below (a: 13.6 mm at 360×690, 9.3 mm
       at 360×710). From 700 px on its board stands on the left when that gives a letter at least 1 mm higher (6 CSS px
       of x-height, which is 50 units) than the board above would; otherwise above, as before. */
    const wh = window.innerHeight, low = wh < 700, lw = hwLayout(l).w + 32, cw = el.clientWidth || 332, sideH = Math.min(Math.max(wh - 208, wh * .3), 380),
      sideSc = Math.min((cw - 150) / lw, sideH / 182), upW = Math.min(cw - 36, 640) / lw,
      side = l.length < 2 ? low || 50 * (sideSc - Math.min(upW, Math.min(wh * .3, 380) / 182)) >= 6 : low && sideSc >= Math.min(upW, wh * .44 / 182);
    const rest = `${kw ? `<button class="keyw" onclick="spk++;sayLuo(I('${kw.id}'))">${emo(kw.pic, kw)} <span class="hand">${hiFirst(luoOf(kw), l)}</span></button>` : ''}
      <div class="syls">${[l].concat(syl).map(s => `<button class="syl" onclick="X.syl('${slug(s)}')">${H(s)}</button>`).join('')}</div>
      ${l.length > 1 ? `<div class="note c">${H(l.split('').join(' + '))} → ${H(l)}</div>` : ''}${canSyl() ? '' : '<div class="novoice">🎙️ ?</div>'}`;
    el.innerHTML = `<div class="card${side ? ' lside' : ''}">${side ? '' : pen(kw || {})}<div class="wbox big"></div>${side ? `<div>${pen(kw || {})}${rest}</div>` : rest}</div>${nextBtn('exDone(true,false)')}`;
    ex.wst = ex.wst || {}; WR = writer(el.querySelector('.wbox'), Object.assign(ex.wst, {text: l, lvl: 1, small: !low, maxW: side ? cw - 150 : 0, maxH: side ? sideH : 0}), introDone);
    if (ses.fresh) X.liSay(ex);
  },
  eintro(ex, el) {
    const it = ex.it;
    el.innerHTML = `<div class="card"><div class="erow"><div class="wbox half"></div><div class="wbox half"></div></div>
      <button class="keyw" onclick="X.elSay()">${emo(it.pic, it)} <span class="hand">${hiFirst(it.en, it.letter)}</span> ${icon('listen', '🔊')}</button></div>${nextBtn('exDone(true,false)')}`;
    const b = el.querySelectorAll('.wbox'); ex.w1 = ex.w1 || {}; ex.w2 = ex.w2 || {};
    const small = window.innerHeight >= 700;   // #195: a low window gives the boards 44 % of its height, as far as their half of the width allows
    writer(b[0], Object.assign(ex.w1, {text: it.letter.toUpperCase(), lvl: 1, small, noDemo: true}), () => {}); WR = writer(b[1], Object.assign(ex.w2, {text: it.letter, lvl: 1, small}), introDone);
    if (ses.fresh) X.elSay();
  },
  ch(ex, el) {
    if (!ex.st) ex.st = {sel: -1};
    const st = ex.st, lock = st.sel >= 0, opts = ex.kind === 'first' ? ex.opts.map(o => ({v: o.id, h: picH(o)})) : ex.opts, good = lock && opts[st.sel].v === ex.ans;
    const prompt = ex.kind === 'first' ? `${H(ex.l, 'xl')}<button class="spk" onclick="X.chSay(1)">${icon('listen', '🔊')}</button>` : ex.prompt;
    el.innerHTML = `<div class="card prompt">${prompt}</div>
      <div class="opts pics n${opts.length}">${opts.map((o, i) => `<button class="opt ${lock ? (o.v === ex.ans ? 'good' : i === st.sel ? 'bad' : '') : i === st.nm ? 'sel' : ''}" onclick="X.ch(${i})">${o.h}${ex.kind === 'first' ? `<span class="under hand${ghostIf(!lock)}">${hiFirst(luoOf(I(o.v)), ex.l)}</span>` : ''}</button>`).join('')}</div>
      ${ansArea(lock, good)}`;
    if (!lock && ex.kind === 'first' && ses.fresh) X.chSay(0);
  },
  find(ex, el) {
    if (!ex.st) ex.st = {hit: {}, bad: -1, miss: 0};
    const st = ex.st, need = ex.cells.filter(c => c === ex.l).length, got = Object.keys(st.hit).length;
    el.innerHTML = `<div class="card prompt">${H(ex.l, 'xl')}<div class="note c">${'●'.repeat(got)}${'○'.repeat(need - got)}</div></div>
      <div class="fgrid">${ex.cells.map((c, i) => `<button class="fc ${st.hit[i] ? 'good' : ''} ${st.bad === i ? 'bad shake' : ''}" onclick="X.find(${i})">${H(c)}</button>`).join('')}</div>`;
  },
  blend(ex, el) {
    if (!ex.st) ex.st = {v: null, n: 0};
    const st = ex.st;
    el.innerHTML = `<div class="card"><div class="blend ${st.v ? 'on' : ''}"><span class="bt1">${H(ex.c)}</span><span class="bt2">${H(st.v || '?')}</span></div>
      <div class="bres">${st.v ? H(ex.c + st.v, 'xl') : ''}</div>
      <div class="syls">${ex.vs.map(v => `<button class="syl" onclick="X.blend('${v}')">${H(v)}</button>`).join('')}</div></div>
      ${st.n >= Math.min(2, ex.vs.length) ? nextBtn('exDone(true,false)') : ''}`;
  },
  kb(ex, el) {
    const it = ex.it, target = LG(luoOf(it)); if (!ex.st) ex.st = {typed: [], miss: 0, bad: false, show: false};
    const st = ex.st, keys = ex.keys.filter((k, i, a) => a.indexOf(k) === i && k !== "'");
    el.innerHTML = `<div class="card prompt">${pen(it)}${picH(it, 'lg')}${canLuo(it) ? `<button class="spk" onclick="spk++;sayLuo(I2())">${icon('listen', '🔊')}</button>` : ''}</div>
      <div class="slots sp ${st.bad ? 'shake' : ''}">${st.show ? H(luoOf(it), 'ans') : target.map((g, i) => `<span class="slot ${st.typed[i] ? 'full' : ''}">${H(st.typed[i] || '')}</span>`).join('')}</div>
      <div class="kbd">${keys.map(k => `<button class="key" onclick="X.kb('${k.replace(/'/g, "\\'")}')">${H(k)}</button>`).join('')}<button class="key del" onclick="X.kbDel()">⌫</button></div>
      ${st.show ? nextBtn('exDone(false)') : ''}`;
    if (ses.fresh && !ses.chk && hasLuo(it)) { ++spk; sayLuo(it); }   // #30: once, as the tiles exercise does
  },
  tf(ex, el) {
    if (!ex.st) ex.st = {sel: null};
    const st = ex.st, lock = st.sel !== null, good = lock && st.sel === ex.truth;
    el.innerHTML = `<div class="card prompt"><div class="pic xl">${emo(ex.pic)}</div><div class="tfs">${H(ex.text, 'md')}</div><button class="spk${ghostIf(!lock)}" onclick="X.tfSay()">${icon('listen', '🔊')}</button></div>
      <div class="opts pics n2"><button class="opt tfb ${lock && ex.truth ? 'good' : ''} ${lock && st.sel === true && !ex.truth ? 'bad' : ''}" onclick="X.tf(true)">✅</button>
      <button class="opt tfb ${lock && !ex.truth ? 'good' : ''} ${lock && st.sel === false && ex.truth ? 'bad' : ''}" onclick="X.tf(false)">❌</button></div>
      ${ansArea(lock, good)}`;
  }
});
Object.assign(X, {
  /* the letter introduction speaks in one chain (#208): the spoken instruction, the letter's sound, then the key word
     after the sound has ended (no earlier than 1.8 s after the sound began, as before; at most 5 s for a sound whose end
     never comes). The key word had its own timer: its ++spk dropped the letter's sound while that still waited for an
     instruction longer than 1.8 s. A newer sound, a tap on 🔊 or a syllable, or another screen ends the chain. */
  async liSay(ex) { const k = ++spk, s = lsound(ex.l), kw = I(KEYW[ex.l]), live = () => k === spk && view === 'ses' && !!ses && cur() === ex;
    if (await insHeld() || !live()) return;
    const t0 = Date.now();
    if (s && canLuo(s)) await Promise.race([sayLuo(s), wait(5000)]);
    if (!kw || !live()) return;
    await wait(Math.max(250, 1800 - (Date.now() - t0)));
    if (live()) sayLuo(kw); },
  wsay() { const ex = cur(), t = ex.text || ''; ++spk;
    if (ex.it) return ex.it.topic === 'cvc' || !luoOf(ex.it) ? sayEn(ex.it) : canLuo(ex.it) ? sayLuo(ex.it) : sayEn(ex.it);
    if (ex.eng || /^[A-Z]$/.test(t)) { const a = I('abc_' + t.toLowerCase()); if (a) return sayAbc(a); }
    const nm = I('name_' + t.charAt(0).toLowerCase()); if (nm && nm.en === t) return sayEn(nm);
    const sy = sylItem(t); if (sy && canLuo(sy)) sayLuo(sy); },
  /* first sound: the letter's sound, then (#30) each picture's Dholuo word in the order on the screen, 250 ms apart, the
     card being named marked (st.nm). Only before the answer and not in the reading check; a picture without a recording
     is skipped. tap = the 🔊 (stops what plays); a tap on a picture answers and stops the names (X.ch). */
  async chSay(tap) { const ex = cur(); if (ex.kind !== 'first') return; if (tap) stopSound(); const k = ++spk, st = ex.st;
    if (canLuo(lsound(ex.l))) await sayLuo(lsound(ex.l)); else if (await insHeld()) return;   // no sound of the letter: the names (and their mark) still wait for the spoken instruction
    const live = () => k === spk && view === 'ses' && !!ses && cur() === ex && st.sel < 0;
    if (!live() || ses.chk) return;
    /* a stopped recording never ends: the name also ends as soon as the names are no longer wanted, so no mark stays */
    const say = it => new Promise(r => { const end = () => { clearInterval(t); r(); }, t = setInterval(() => { if (!live()) end(); }, 100); sayLuo(it).then(end, end); });
    for (let i = 0; i < ex.opts.length; i++) { const it = ex.opts[i]; if (!hasLuo(it)) continue;
      await wait(250); if (!live()) break;
      chMark(ex, i, k); await say(it); if (!live()) break; }
    if (st.nk === k && st.nm >= 0 && ses && cur() === ex) chMark(ex, -1); },
  ch(i) {
    const ex = cur(), st = ex.st; if (st.sel >= 0) { if (ex.kind === 'first' && !ses.chk && Date.now() - st.t >= CH_WAIT) chWord(ex, i); return; }
    if (ex.kind === 'first') { stopSound(); st.nm = -1; }   // #30: the names stop
    st.sel = i; st.t = Date.now(); const opts = ex.kind === 'first' ? ex.opts.map(o => ({v: o.id})) : ex.opts, ok = opts[i].v === ex.ans, me = ses, at = ses.i;
    tapped(ok); beep(ok); render(); if (!ok) goInView(); ++spk; let snd = null;
    if (ex.kind === 'first') { const it = I(ex.ans); if (canLuo(it)) snd = sayLuo(it); }
    else if (ex.kind === 'count') { const it = I(['', 'num_one', 'num_two', 'num_three', 'num_four', 'num_five', 'num_six', 'num_seven', 'num_eight', 'num_nine'][ex.num]) || I('num_zero'); if (it) snd = sayBoth(it); }
    else if (ex.kind === 'name') snd = sayEn(ex.sayIt, ex.ans.replace("'", ''));
    const go = () => { if (ses === me && ses.i === at && view === 'ses') exDone(ok); };
    if (ok) afterSound(snd, 1500, go); else if (ses.chk) ses.timer = setTimeout(go, 900);   // #248: right, after the answer's sound
  },
  find(i) {
    const ex = cur(), st = ex.st; if (st.hit[i]) return;
    if (ex.cells[i] === ex.l) { st.hit[i] = 1; st.bad = -1; beep(true); } else { st.bad = i; st.miss++; beep(false); }
    render(); const snd = ex.lang !== 'en' ? tapSound(lsound(ex.cells[i]), 250) : null;   // #30: after the beep, right or wrong
    if (Object.keys(st.hit).length === ex.cells.filter(c => c === ex.l).length) { const me = ses, at = ses.i; afterSound(snd, 700, () => { if (ses === me && ses.i === at) exDone(st.miss <= 1); }); }   // #248
  },
  blend(v) { const ex = cur(), st = ex.st; st.v = v; st.n++; render(); const it = sylItem(ex.c + v); ++spk; if (it && canLuo(it)) setTimeout(() => sayLuo(it), 350); },
  kb(k) {
    const ex = cur(), st = ex.st, target = LG(luoOf(ex.it)); if (st.show || st.typed.length >= target.length) return; st.typed.push(k); st.bad = false;
    if (st.typed.length === target.length) {
      const ok = st.typed.join('') === target.join(''), me = ses, at = ses.i; beep(ok);
      if (ok) { render(); ++spk; afterSound(canLuo(ex.it) ? sayLuo(ex.it) : null, 1300, () => { if (ses === me && ses.i === at && view === 'ses') exDone(st.miss === 0); }); return; }   // #248
      st.miss++; st.bad = true; render();
      if (ses.chk) { ses.timer = setTimeout(() => { if (ses === me && ses.i === at) exDone(false); }, 900); return; }
      ses.timer = setTimeout(() => { if (ses !== me || ses.i !== at) return; let k2 = 0; while (k2 < target.length && st.typed[k2] === target[k2]) k2++; st.typed = st.typed.slice(0, k2); st.bad = false; if (st.miss >= 3) st.show = true; render(); }, 800);
      return;
    }
    render(); tapSound(lsound(k));   // #30: the key's sound (the key that completes the word: the word, above)
  },
  kbDel() { const st = cur().st; if (!st.show) { st.typed.pop(); render(); } },
  tfSay() { const ex = cur(); ++spk; if (ex.lang === 'en') sayEn(ex.sayIt, ex.text); else sayLuo(ex.sayIt); },
  tf(v) { const ex = cur(), st = ex.st; if (st.sel !== null) return; st.sel = v; const ok = v === ex.truth, me = ses, at = ses.i; tapped(ok); beep(ok); render(); if (!ok) goInView();
    let snd = null; if (ex.lang === 'en') { ++spk; snd = sayEn(ex.sayIt, ex.text); } else if (!ses.chk && hasLuo(ex.sayIt)) { ++spk; snd = sayLuo(ex.sayIt); }   // #30
    const go = () => { if (ses === me && ses.i === at && view === 'ses') exDone(ok); };
    if (ok) afterSound(snd, 1300, go); else if (ses.chk) ses.timer = setTimeout(go, 900); }   // #248: right, after the answer's sound
});

/* ================= READING BOOKS ================= */
/* #245: the picture tasks before a booklet. A line is asked only if its picture shows a word of the line: the picture of
   a word whose Dholuo stands in the line (also a decoration picture `~`: next to the line it is clear; or the page's own
   picture, pics/own/<page id>.svg); a symbol (❤️) or another drawing
   (🐶 for the dog 🐕) gets no task, the line is read in the booklet. The other pictures are clear pictures of other words
   (kidPic): never the picture of a page of the booklet, nor of (or a look-alike of) a word whose Dholuo stands in one of
   its lines, nor any picture from the topic of such a word: *chiemo* (food) stands in the line, so no banana beside it,
   *winyo* (bird), so no other animal – so a wrong picture never also fits the line. Computed, so it follows the data and
   helpers' corrections. */
const bkWords = s => String(s).toLowerCase().replace(/[’‘ʼ`´]/g, "'").split(/\s+/).map(w => w.replace(/[^a-z']/g, '').replace(/^'+/, '')).filter(Boolean);
const bkHas = (w, L) => w.length > 0 && L.some((_, i) => w.every((x, j) => L[i + j] === x));   // the words w, in a row, in the line L
const bkPic = s => String(s).replace(/[\uFE0F\u{1F3FB}-\u{1F3FF}]/gu, '');
function bookPicks(its) {
  const lines = its.map(it => bkWords(luoOf(it))), ws = KIND.w.filter(x => x.pic && luoOf(x)).map(x => [x, bkWords(luoOf(x))]);
  const said = ws.filter(([, w]) => lines.some(L => bkHas(w, L))), off = new Set(its.concat(said.map(([x]) => x)).map(x => bkPic(x.pic))), sh = sharedPics(), tp = new Set(said.map(([x]) => x.topic));
  ws.forEach(([x]) => { if (tp.has(x.topic)) off.add(bkPic(x.pic)); });   // also a picture that a word of such a topic shares (🌾 farm and millet)
  const alt = ws.map(([x]) => x).filter(x => kidPic(x, sh) && !['pl', 'cvc', 'tr'].includes(x.topic) && !off.has(bkPic(x.pic)) && !said.some(([y]) => lookAlike(x, y)));
  return its.filter((it, i) => OWN[it.id] || said.some(([x, w]) => bkPic(x.pic) === bkPic(it.pic) && bkHas(w, lines[i])))
    .map(it => Object.assign(pk(it, 'n>p', alt, 3, 1), {only: true}));   // only: the other pictures only from alt (pickSt)
}
function bookSession(u) {
  const its = u.ids.map(I).filter(it => it && luoOf(it)), q = bookPicks(its);
  q.push({t: 'book', u});
  const sh = its.map(luoOf).filter(t => t.length <= 16).sort((a, b) => a.length - b.length)[0]; if (sh) q.push(W(sh, 'copy'));
  return q;
}
/* #230: a booklet in pages of the whole lines that fit above ▶, measured when drawn (st.i first line, k lines, back:
   the pages before). All fit under the title card: one page as before; not even one: it scrolls, ▶ sticky (#211). */
const BOOK_WAIT = 500;   // ms after a turn in which ▶ ignores taps (#31)
EX.book = (ex, el) => {
  const st = ex.st || (ex.st = {i: 0, k: 0, back: [], at: 0}), R = e => e.getBoundingClientRect();
  if (scrollY) scrollTo(0, 0);
  el.classList.remove('bkpg');
  el.innerHTML = (st.i ? '<button class="small-link bkb" onclick="X.bookBack()" aria-label="Back">‹</button>' : `<div class="card"><div class="pic md">${emo(ex.u.e)}</div><div class="tt">${H(ex.u.book.luo)}</div></div>`) + `
    <div class="story">${ex.u.ids.slice(st.i).map(I).map(it => `<button onclick="spk++;sayLuo(I('${it.id}'))"><span class="bp">${emo(it.pic, it)}</span><span><span class="tt2">${H(luoOf(it))}</span><span class="nt2 en">${esc(it.en)}</span></span></button>`).join('')}</div>
    ${nextBtn('X.bookGo()', '', 'bk')}`;   // bk: ▶ stays at the lower edge of the window (#211, app.css)
  const ls = [...el.querySelectorAll('.story button')], go = el.querySelector('.go.bk'), g = R(go);
  st.k = ls.length;
  if (!st.i && g.top >= 0 && g.bottom <= innerHeight && ls.every(l => R(l).bottom <= g.top)) return;
  el.classList.add('bkpg');
  const bot = ls.map(l => R(l).bottom), gap = 16 + (parseFloat(getComputedStyle(el).rowGap) || 0);   // .story's margin + gap
  ls.forEach(l => l.style.display = 'none'); const top = R(go).top; ls.forEach(l => l.style.display = '');
  let k = 0; while (k < ls.length && bot[k] + gap <= top) k++;
  if (!k) return el.classList.remove('bkpg');
  ls.slice(k).forEach(l => l.remove()); st.k = k;
  if (document.fonts && document.fonts.status !== 'loaded') document.fonts.ready.then(() => bookRedraw(ex));
};
const bookRedraw = ex => { if (view === 'ses' && ex && ex.t === 'book' && cur() === ex) EX.book(ex, $('exb')); };
const bookTurn = (st, i) => { st.i = i; st.at = Date.now(); scrollTo(0, 0); render(); };
X.bookGo = () => { const ex = cur(), st = ex.st; if (Date.now() - st.at < BOOK_WAIT) return;
  if (st.i + st.k >= ex.u.ids.length) return exDone(true, false);
  st.back.push(st.i); bookTurn(st, st.i + st.k); };
X.bookBack = () => { const st = cur().st; if (st.back.length) bookTurn(st, st.back.pop()); };
let bookRT;   // a turned device: the page in view again from the same first line
addEventListener('resize', () => { clearTimeout(bookRT); bookRT = setTimeout(() => ses && bookRedraw(cur()), 150); });

/* ================= READING CHECK (short, timed – like the EGRA test used in Kenyan schools) ================= */
const CHECK_PARTS = [['letters', '🔤', 'Letters: tap the picture that starts with the letter', 60], ['words', '📖', 'Words: read the word, tap its picture', 60],
  ['sentences', '📜', 'Sentences: read, then ✅ or ❌', 60], ['writing', '✏️', 'Writing: spell 4 words', 0]];
function checkSession() {
  const q = [], words = decWords(LIT_SEQ, true), Ls = shuffle(LIT_SEQ.filter(l => firstSound(l, 1).length));
  const add = (part, list) => list.forEach(e => q.push(Object.assign(e, {part, re: true})));
  CHECK_PARTS.forEach(([name, e, txt, secs]) => {
    q.push({t: 'part', name, e, txt, secs});
    if (name === 'letters') add(name, [].concat(...[0, 1].map(() => Ls.map(l => firstSound(l, 1)[0]))).filter(Boolean).slice(0, 40));
    if (name === 'words') add(name, shuffle(words).slice(0, 40).map(it => pk(it, 'n>p', words, 3, 1)));
    if (name === 'sentences') add(name, tfLuo(30));
    if (name === 'writing') add(name, shuffle(words.filter(it => LG(luoOf(it)).length <= 5)).slice(0, 4).map(it => ({t: 'kb', it, keys: LIT_SEQ})));
  });
  return q;
}
function startCheck(pid) { S.cur = pid; save(); helper = false; learnOK = false; startSession({id: null, en: 'Reading check'}, checkSession()); ses.chk = {}; ses.chkFor = pid; render(); }
EX.part = (ex, el) => {
  el.innerHTML = `<div class="card"><div class="pic xl">${ex.e}</div><div class="nt">${esc(ex.txt)}</div>${ex.secs ? `<div class="tt">⏱️ ${ex.secs}</div>` : ''}</div>${nextBtn('X.part()')}`;
};
X.part = () => { const ex = cur(); ses.partEnd = ex.secs ? Date.now() + ex.secs * 1000 : 0; clearTimeout(ses.ptimer);
  if (ex.secs) { const me = ses; ses.ptimer = setTimeout(() => { if (ses === me && view === 'ses') { clearTimeout(ses.timer); stopSound(); skipPart(); if (ses.i >= ses.q.length) finishCheck(); else render(); } }, ex.secs * 1000); }
  ses.i++; render(); };
function skipPart() { const part = (ses.q[ses.i] || {}).part; ses.partEnd = 0; clearTimeout(ses.ptimer); while (ses.i < ses.q.length && ses.q[ses.i].part && ses.q[ses.i].part === part) ses.i++; }
/* Issue #110 (decided by Philipp): stop rule as in EGRA – a part ends when its first CHECK_STOP answers are all wrong
   (result 0, `stop`); a stopped letters part skips the other parts (`skip`, “not yet”): skipped by the result, not by
   the path. Per part also `fast` (taps < SEEDS.fastMs, for the adult's “maybe guessed”); letters also `miss`. */
const CHECK_STOP = 10;
function chkCount(ex, ok) {
  const r = ses.chk[ex.part] = ses.chk[ex.part] || {ok: 0, n: 0}; r.n++; if (ok) r.ok++; if (ex.fast) r.fast = (r.fast || 0) + 1;
  if (r.n === CHECK_STOP && !r.ok) r.stop = 1;
  if (ex.kind === 'first') { const m = ses.chkL = ses.chkL || {}; m[ex.l] = m[ex.l] || ok; }
}
function chkNext(ex) {
  const r = ex.part && ses.chk[ex.part];
  if (r && r.stop) { skipPart();
    if (ex.part === 'letters') { CHECK_PARTS.forEach(([n]) => { if (n !== 'letters') ses.chk[n] = {ok: 0, n: 0, skip: 1}; }); ses.i = ses.q.length; } }
  else if (ses.partEnd && Date.now() > ses.partEnd) skipPart();
}
function finishCheck() {
  clearTimeout(ses.ptimer); const p = S.profiles.find(x => x.id === ses.chkFor) || P(), r = {}, L = ses.chkL || {};
  CHECK_PARTS.forEach(([n]) => r[n] = ses.chk[n] || {ok: 0, n: 0});
  r.letters.miss = LIT_SEQ.filter(l => L[l] === false);         // missed and not right on its other item, in path order
  p.checks = (p.checks || []).concat([{at: Date.now(), r}]); touchDay(p); save(); beep(true); go('chkres', {pid: p.id});
}
/* one check for the adults (Learners page): numbers with ▲/▼ against the check before, “stopped early”, “not yet”,
   and only there “maybe guessed”. Old checks without these fields show as before. */
const chkGuess = v => v && v.n && (v.fast || 0) * 2 > v.n;
const chkVal = v => !v ? '0' : v.skip ? 'not yet' : v.ok + (v.stop ? ' (stopped early)' : '');
function chkLine(c, prev) {
  const line = CHECK_PARTS.map(([n, e]) => { const v = c.r[n], w = prev && prev.r[n], d = v && w && !v.skip && !w.skip ? v.ok - w.ok : null;
    return `${e} ${chkVal(v)}${d ? (d > 0 ? ' ▲' + d : ' ▼' + -d) : ''}`; }).join(' · ');
  const miss = (c.r.letters || {}).miss || [], g = CHECK_PARTS.filter(([n]) => chkGuess(c.r[n])).map(([, e]) => e);
  return esc(line) + (miss.length ? `<span class="chkno">not yet: ${esc(miss.slice(0, 8).join(', '))}${miss.length > 8 ? ' …' : ''}</span>` : '')
    + (g.length ? `<span class="chkg">${g.join(' ')} maybe guessed (very fast taps)</span>` : '');
}
/* 📏 due: the last check is older than 4 weeks, or there is none and the child has finished a letter lesson.
   Anyalo somo (start C) has no letter lessons: with no check it is due from the first day (#142, a baseline that also
   shows whether the child really reads Dholuo). */
const CHECK_DUE = 28 * 864e5;
function checkDue(p) { const cs = p.checks || []; if (p.dir !== 'en') return false;
  if (cs.length) return Date.now() - cs[cs.length - 1].at > CHECK_DUE;
  return p.start === 'C' || PATH.some(u => u.kind === 'LT' && p.stars[u.id]); }
