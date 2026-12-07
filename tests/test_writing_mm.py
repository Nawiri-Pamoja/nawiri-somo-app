"""#180: tracing judged in millimetres on the screen, on the small screens children really have (360×740 and 320×568).

A finger is off in millimetres, the board checks in model units. 1 mm = 6.3 CSS px (Android: 160 px per inch) = 6.3 / sc
model units, where sc is the board's scale in px per model unit. The other writing tests disturb in model units on
412×860, where a letter is 16.5 mm high. All disturbances here are fixed (no random numbers)."""
import math, string, pytest
from conftest import open_page
from test_writing_check import fine

SIZES = [(360, 740), (320, 568)]
SHAPES = ['sh_down', 'sh_across', 'sh_slant', 'sh_circle', 'sh_hump', 'sh_cup', 'sh_wave', 'sh_zigzag']
GLYPHS = list(string.ascii_lowercase + string.ascii_uppercase + string.digits) + ['ch', 'ny', 'dh', 'th', 'ng', "ng'"] + SHAPES
PX_MM = 6.3

PROBE = r"""
window.__mmSetup = async (text, lvl) => {
  ctx = {av: '🦁', name: 'T'}; if (!P()) mkP('en', 'A');
  startSession({id: null}, [Object.assign({t: 'write', text, lvl, noDemo: true}, SHAPES[text] ? {shape: text} : {}), {t: 'meet', it: I('ani_dog')}]);
  await wait(20); return [...document.querySelectorAll('#exb .wcv')].pop();
};
window.__mmDraw = (cv, pts) => { const r = cv.getBoundingClientRect();
  const ev = (type, p) => { const [x, y] = cv._map(p[0], p[1]);
    cv.dispatchEvent(new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 1, bubbles: true, cancelable: true, isPrimary: true, pointerType: 'touch'})); };
  ev('pointerdown', pts[0]); for (const p of pts.slice(1)) ev('pointermove', p); ev('pointerup', pts[pts.length - 1]); };
window.__mmState = () => { const st = cur().st; return {ok: st.ok, miss: st.miss, cur: st.cur, next: getComputedStyle(document.querySelector('#exb .wnext')).display !== 'none'}; };
window.__mmInfo = async (text, lvl) => { const cv = await __mmSetup(text, lvl); return [cv._strokes, cv._map(1, 0)[0] - cv._map(0, 0)[0]]; };
// the state after each pen-down (stops when the letter is done)
window.__mmTrace = async (text, lvl, strokes) => { const cv = await __mmSetup(text, lvl), log = [];
  for (const s of strokes) { __mmDraw(cv, s); log.push(__mmState()); if (log[log.length - 1].ok) break; }
  return log; };
true
"""

class Board:
    def __init__(self, page): self.page = page; self.cache = {}
    def info(self, text, lvl=1):
        """the model strokes and how many model units 1 mm on the screen is"""
        if (text, lvl) not in self.cache:
            m, sc = self.page.evaluate("([t, l]) => __mmInfo(t, l)", [text, lvl]); self.cache[(text, lvl)] = (m, PX_MM / sc)
        return self.cache[(text, lvl)]
    def trace(self, text, lvl, strokes):
        return self.page.evaluate("([t, l, s]) => __mmTrace(t, l, s)", [text, lvl, [s for s in strokes if s]])
    def end(self, text, lvl, strokes): return self.trace(text, lvl, strokes)[-1]

@pytest.fixture(params=SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def board(browser, app_url, request):
    w, h = request.param
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)   # a phone: no scrollbar beside the page
    pg.evaluate(PROBE)
    yield Board(pg)
    assert pg.errors == [], pg.errors
    c.close()

# ---------- disturbances (model units; the tests pass millimetres × the board's units per mm) ----------
def plen(s): return sum(math.dist(s[i], s[i - 1]) for i in range(1, len(s)))
def short(s, d):
    """The stroke without its first and last d units. A short stroke loses at most 30 % at each end: at 320 px the stem of
    an "n" is 11 mm long, and 4 mm off both ends would leave 3 mm of ink, which is no longer the stroke (coverage)."""
    if len(s) < 2: return s
    L = plen(s); d = min(d, .3 * L); out, t = [], 0
    for i in range(1, len(s)):
        a, b = s[i - 1], s[i]; l = math.dist(a, b)
        for u in (d, L - d):
            if l > 0 and t <= u < t + l: f = (u - t) / l; out.append([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f])
        if d < t + l < L - d: out.append(list(b))
        t += l
    return out
def longer(s, d):
    """the stroke drawn d units too far at both ends, straight on"""
    if len(s) < 2: return s
    def out(p, q): l = math.dist(p, q); return [p[0] + (p[0] - q[0]) * d / l, p[1] + (p[1] - q[1]) * d / l]
    return [out(s[0], s[1])] + list(s) + [out(s[-1], s[-2])]
def moved(s, dx, dy=0): return [[x + dx, y + dy] for x, y in s]
def all_pairs(): return [(g, lvl) for g in GLYPHS for lvl in (1, 2)]

# ================= correct strokes that miss their ends by a few millimetres =================
def test_strokes_4_mm_short_at_both_ends_are_accepted(board):   # before #180: 150 of 152 at 320 px got no reaction or a ✗
    bad = []
    for g, lvl in all_pairs():
        m, mm = board.info(g, lvl); r = board.end(g, lvl, fine([short(s, 4 * mm) for s in m]))
        if not r['ok'] or r['miss']: bad.append((g, lvl, r))
    assert not bad, (len(bad), bad)

def test_strokes_short_and_beside_the_line_are_accepted(board):   # 2.5 mm short at both ends and 2 mm to the right
    bad = []
    for g, lvl in all_pairs():
        m, mm = board.info(g, lvl); r = board.end(g, lvl, fine([moved(short(s, 2.5 * mm), 2 * mm) for s in m]))
        if not r['ok'] or r['miss']: bad.append((g, lvl, r))
    assert not bad, (len(bad), bad)

def test_a_word_with_short_strokes_is_accepted(board):   # "mama": the board is small, 15 model units are under 2 mm
    m, mm = board.info('mama', 2)
    assert 15 / mm < 2.1, 15 / mm                         # this is what made a correct stroke fail
    r = board.end('mama', 2, fine([short(s, 2 * mm) for s in m]))
    assert r['ok'] and not r['miss'], r

# ================= the wider ends are only for the stroke that is due =================
def test_a_long_stem_of_t_is_not_also_its_crossbar(board):
    for g in ('t', 'th'):
        for lvl in (1, 2):
            m, mm = board.info(g, lvl); r = board.end(g, lvl, fine([longer(m[0], 1.5 * mm)]))
            assert r['cur'] == 1 and not r['miss'] and not r['ok'], (g, lvl, r)
    for lvl in (1, 2):
        m, mm = board.info('th', lvl); r = board.end('th', lvl, fine([longer(s, 1 * mm) for s in m]))
        assert r['ok'] and not r['miss'], (lvl, r)

# ================= still not accepted while tracing =================
def test_last_stroke_missing_is_not_accepted(board):
    bad = [(g, lvl) for g, lvl in all_pairs() if len(board.info(g, lvl)[0]) > 1 and board.end(g, lvl, fine(board.info(g, lvl)[0][:-1]))['ok']]
    assert not bad, bad

def test_backwards_is_not_accepted(board):
    bad = []
    for g, lvl in all_pairs():
        m, mm = board.info(g, lvl)
        if board.end(g, lvl, fine([s[::-1] for s in m]))['ok']: bad.append((g, lvl, 'exact'))
        if board.end(g, lvl, fine([short(s, 4 * mm)[::-1] for s in m]))['ok']: bad.append((g, lvl, '4 mm short'))
    assert not bad, bad

def test_an_o_is_not_an_a(board):
    for lvl in (1, 2):
        m, mm = board.info('a', lvl); cx = sum(p[0] for p in m[0]) / len(m[0])
        circle = [[cx + 25 * math.cos(math.radians(a)), 75 - 25 * math.sin(math.radians(a))] for a in range(30, 400, 8)]
        r = board.end('a', lvl, [circle])
        assert not r['ok'] and r['cur'] <= 1, (lvl, r)      # at most the round part counts, the stem is still missing

# ================= never stuck: ▶ after three strokes without effect =================
def beside(board, g, lvl, k):
    """stroke k of g drawn beside its line: too far to count, too near for a ✗ (5.5 mm at 360 px, 4.5 mm at 320 px)"""
    m, mm = board.info(g, lvl); return moved(fine(m)[k], (5.5 if board.page.viewport_size['width'] >= 360 else 4.5) * mm)

def test_three_strokes_without_effect_show_the_way_on(board):
    for lvl in (1, 2):
        b = beside(board, 'l', lvl, 0); log = board.trace('l', lvl, [b, b, b])
        assert [(r['cur'], r['miss'], r['ok']) for r in log] == [(0, 0, False)] * 3, (lvl, log)   # no reaction at all
        assert [r['next'] for r in log] == [False, False, True], (lvl, log)
        board.page.click('#exb .wnext'); board.page.wait_for_timeout(100)
        assert board.page.evaluate("() => ses.i") == 1, lvl                                        # ▶ goes on

def test_an_accepted_stroke_resets_the_count(board):
    for lvl in (1, 2):
        m, mm = board.info('sh_down', lvl); b0, b1 = beside(board, 'sh_down', lvl, 0), beside(board, 'sh_down', lvl, 1)
        log = board.trace('sh_down', lvl, [b0, b0, fine(m)[0], b1, b1, b1])
        assert [(r['cur'], r['miss']) for r in log] == [(0, 0), (0, 0), (1, 0), (1, 0), (1, 0), (1, 0)], (lvl, log)
        assert [r['next'] for r in log] == [False, False, False, False, False, True], (lvl, log)
