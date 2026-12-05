"""How well the tracing board judges a letter: every glyph (a–z, A–Z, 0–9) at the guided (1), dots (2) and free (3) level.
Drawing is simulated with touch events straight on the board (fast: no mouse moves).

Tests marked xfail(strict=True) document known weaknesses (issue numbers in the reason). When one gets fixed, the test
starts to pass and pytest reports it as XPASS(strict) = failure: then simply remove the xfail mark."""
import math, random, string, pytest

GLYPHS = list(string.ascii_lowercase + string.ascii_uppercase + string.digits)
CONCEPT = '#81'   # what the board should accept, and what not

PROBE = r"""
window.__hwSetup = async (text, lvl) => {
  ctx = {av: '🦁', name: 'T'}; if (!P()) mkP('en', 'A');
  startSession({id: null}, [{t: 'write', text, lvl, noDemo: true}, {t: 'meet', it: I('ani_dog')}]);
  await wait(20); return [...document.querySelectorAll('#exb .wcv')].pop();
};
window.__hwDraw = (cv, pts) => { const r = cv.getBoundingClientRect();
  const ev = (type, p) => { const [x, y] = cv._map(p[0], p[1]);
    cv.dispatchEvent(new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 1, bubbles: true, cancelable: true, isPrimary: true, pointerType: 'touch'})); };
  ev('pointerdown', pts[0]); for (const p of pts.slice(1)) ev('pointermove', p); ev('pointerup', pts[pts.length - 1]); };
// 'ok' = accepted by itself, 'ok-check' = accepted when ✓ is pressed (free level), 'wrong' = rejected, 'waits' = still waiting
window.__hwProbe = async (text, lvl, strokes) => { const cv = await __hwSetup(text, lvl), ex = cur();
  for (const s of strokes) { const miss = ex.st.miss; __hwDraw(cv, s); if (ex.st.ok) return 'ok'; if (ex.st.miss > miss) return 'wrong'; }
  if (lvl === 3) { WR.check(); return ex.st.ok ? 'ok-check' : 'wrong'; }
  return 'waits'; };
true
"""

@pytest.fixture
def board(page):
    page.evaluate(PROBE)
    models = {}
    def model(text):
        if text not in models: models[text] = page.evaluate("async ([t]) => (await __hwSetup(t, 1))._strokes", [text])
        return models[text]
    def probe(text, lvl, strokes):
        return page.evaluate("([t, l, s]) => __hwProbe(t, l, s)", [text, lvl, [s for s in strokes if s]])
    def accepted(text, lvl, strokes): return probe(text, lvl, strokes) in ('ok', 'ok-check')
    board.model, board.probe, board.accepted, board.page = model, probe, accepted, page
    return board

# ---------- synthetic drawings (model units: top line 0, middle 50, base 100, descender 150) ----------
def resample(s, step=2):
    if len(s) < 2: return list(s)
    out, rest = [s[0]], step
    for i in range(1, len(s)):
        (x0, y0), (x1, y1) = s[i - 1], s[i]; d = math.dist((x0, y0), (x1, y1))
        while d >= rest: t = rest / d; x0 += (x1 - x0) * t; y0 += (y1 - y0) * t; out.append([x0, y0]); d -= rest; rest = step
        rest -= d
    return out + [list(s[-1])]
def line(a, b): n = max(1, int(math.dist(a, b) / 2)); return [[a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n] for i in range(n + 1)]
def bbox(strokes): pts = [p for s in strokes for p in s]; return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
def one_go(strokes):   # never lifting the finger: straight joins between the strokes
    out = list(strokes[0])
    for s in strokes[1:]: out += line(out[-1], s[0])[1:] + list(s)
    return out
def shaky(strokes, amp, seed): r = random.Random(seed); return [[[x + r.uniform(-amp, amp), y + r.uniform(-amp, amp)] for x, y in s] for s in strokes]
def scale(strokes, f): x0, y0, x1, y1 = bbox(strokes); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; return [[[cx + (x - cx) * f, cy + (y - cy) * f] for x, y in s] for s in strokes]
def zigzag(x0, y0, x1, y1, rows):
    pts = []
    for i in range(rows + 1): y = y0 + (y1 - y0) * i / rows; pts += [[x0, y], [x1, y]] if i % 2 == 0 else [[x1, y], [x0, y]]
    return resample(pts)
def fine(strokes): return [resample(s) if len(s) > 1 else s for s in strokes]

# ================= what works today (must stay so) =================
def test_correct_writing_is_accepted_at_every_level(board):
    bad = []
    for g in GLYPHS:
        m = board.model(g)
        for lvl in (1, 2, 3):
            if not board.accepted(g, lvl, fine(m)): bad.append(f'{g} L{lvl} exact')
        if not board.accepted(g, 1, fine(shaky(m, 4, 1))): bad.append(f'{g} L1 shaky')
        for name, st in (('shaky', shaky(m, 4, 2)), ('0.85x', scale(m, .85)), ('1.2x', scale(m, 1.2))):
            if not board.accepted(g, 3, fine(st)): bad.append(f'{g} L3 {name}')
    assert not bad, bad

def test_wrong_direction_is_caught_while_tracing(board):
    bad = [f'{g} L{lvl}' for g in GLYPHS for lvl in (1, 2) if board.accepted(g, lvl, fine([s[::-1] for s in board.model(g)]))]
    assert not bad, bad

def test_mirror_letters_are_told_apart(board):
    bad = [f'{t}<-{d} L{lvl}' for t, d in (('b', 'd'), ('d', 'b'), ('p', 'q'), ('q', 'p')) for lvl in (1, 2, 3) if board.accepted(t, lvl, fine(board.model(d)))]
    assert not bad, bad

def test_a_in_one_go_is_fine(board):
    for g in 'abdhknpqu':
        for lvl in (1, 2):
            assert board.accepted(g, lvl, [resample(one_go(board.model(g)))]), (g, lvl)

# ================= known weaknesses (strict xfail: remove the mark when fixed) =================
@pytest.mark.xfail(strict=True, reason='#82: free writing accepts an "o" as "a"')
def test_an_o_is_not_an_a_in_free_writing(board):
    circle = [[37.25 + 25 * math.cos(math.radians(a)), 75 + 25 * math.sin(math.radians(a))] for a in range(-30, -391, -6)]
    assert not board.accepted('a', 3, [circle])

@pytest.mark.xfail(strict=True, reason='#82: free writing accepts letters with a part missing')
def test_missing_parts_are_not_accepted_in_free_writing(board):
    bad = [g for g in ('i', 'j', 'r', 'u', 'a') if board.accepted(g, 3, fine(board.model(g)[:1]))]
    assert not bad, bad

@pytest.mark.xfail(strict=True, reason='#82: free writing accepts other letters')
def test_other_letters_are_not_accepted_in_free_writing(board):
    pairs = [('a', 'o'), ('a', 'c'), ('a', 'e'), ('o', 'c'), ('o', 'n'), ('u', 'n'), ('n', 'h'), ('i', 'l'), ('6', '0'), ('8', '3'), ('C', 'O')]
    bad = [f'{t}<-{d}' for t, d in pairs if board.accepted(t, 3, fine(board.model(d)))]
    assert not bad, bad

@pytest.mark.xfail(strict=True, reason='#83: colouring in the letter area is accepted')
def test_colouring_in_is_not_accepted(board):
    bad = []
    for g in 'aemsxBEK25':
        x0, y0, x1, y1 = bbox(board.model(g))
        for lvl in (1, 3):
            if board.accepted(g, lvl, [zigzag(x0 - 4, y0 - 4, x1 + 4, y1 + 4, 12)]): bad.append(f'{g} L{lvl}')
    assert not bad, bad

@pytest.mark.xfail(strict=True, reason='#83: scribbling on after the letter, or going over it again and again, is accepted')
def test_scribbling_on_is_not_accepted(board):
    bad = []
    for g in 'adlmosBE2':
        m = board.model(g); og = resample(one_go(m)); x0, y0, x1, y1 = bbox(m)
        for lvl in (1, 3):
            if board.accepted(g, lvl, [og + zigzag(x0 - 10, max(y0, 20), x1 + 10, min(y1, 140), 6)]): bad.append(f'{g} L{lvl} scribble')
            if board.accepted(g, lvl, [og + og[::-1] + og]): bad.append(f'{g} L{lvl} 3x')
    assert not bad, bad

def test_one_movement_without_lifting(board):
    bad = [f'{g} L{lvl}' for g in 'mrgMN5' for lvl in (1, 2) if not board.accepted(g, lvl, [resample(one_go(board.model(g)))])]
    assert not bad, bad

def test_one_movement_shaky_is_fine(board):   # #84: a child's finger shakes; checked 5 Dec: before the fix m, r, M, 5 failed every time
    bad = [f'{g} L{lvl} seed {seed}' for g in 'mrgMN5aun' for lvl in (1, 2) for seed in (1, 2)
           if not board.accepted(g, lvl, [resample(one_go(shaky(board.model(g), 3, seed)))])]
    assert not bad, bad

def test_one_movement_the_wrong_way_is_not_accepted(board):   # #84: each stroke's direction is checked on its own part
    bad = [f'{g} L{lvl}' for g in 'mrgMN5abdhknpqu' for lvl in (1, 2) if board.accepted(g, lvl, [resample(one_go(board.model(g))[::-1])])]
    assert not bad, bad

@pytest.mark.xfail(strict=True, reason='#86: a correct stroke in another order is called wrong')
def test_strokes_in_another_order_are_fine(board):
    bad = [f'{g} L{lvl}' for g in 'dhmnrTH' for lvl in (1, 2) if not board.accepted(g, lvl, fine(board.model(g)[::-1]))]
    assert not bad, bad

def test_trying_again_at_once_after_a_mistake(board):   # #89: a touch during the replay stops it
    page = board.page
    m = board.model('l')
    res = page.evaluate("""async ([bad, good]) => { const cv = await __hwSetup('l', 1), ex = cur();
      __hwDraw(cv, bad); await wait(50); __hwDraw(cv, good); return [ex.st.miss, ex.st.ok]; }""", [m[0][::-1], fine(m)[0]])
    assert res == [1, True], res

def test_touch_stops_the_replay_in_free_writing(board):   # #89: the hint shape does not stay on while the child writes again
    page = board.page
    m = board.model('l')
    res = page.evaluate("""async ([bad, good]) => { const cv = await __hwSetup('l', 3), ex = cur();
      __hwDraw(cv, bad); WR.check(); await wait(1100); const wasOn = ex.st.overlay; __hwDraw(cv, good);
      return [ex.st.fails, wasOn, ex.st.overlay, ex.st.ink.length]; }""", [[[0, 120], [60, 120]], fine(m)[0]])
    assert res == [1, True, False, 1], res
