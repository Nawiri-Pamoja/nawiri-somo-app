"""#184 B: guided tracing, the start dot, its number and the arrows of the next stroke lay under the child's own ink.

paint() drew them first and the green ink of the finished strokes on top. Where the next stroke starts on the stroke
before (the stem of u, the humps of n and m, the bars of E …) the child saw a green knob without a number and no arrow.
Now, at the guided level, they are drawn above the green ink (still under a try that waits, the live stroke and the replay).

The board is read with getImageData right after the pen-up, in the same step (nothing waits for a moment).
At 360×740 and 320×568. All inputs are fixed."""
import string, pytest
from conftest import open_page
from test_writing_check import fine
from test_writing_mm import SIZES
from test_writing_fade import PROBE, Board

LOOK = r"""
// the canvas pixel of a point (model units): cv._map() gives CSS px of the drawing, the canvas has devicePixelRatio pixels per CSS px
window.__sdAt = p => { const [x, y] = __fdCv()._map(p[0], p[1]); return [x * devicePixelRatio, y * devicePixelRatio]; };
window.__sdPix = p => { const [x, y] = __sdAt(p); return [...__fdCv().getContext('2d').getImageData(Math.round(x), Math.round(y), 1, 1).data]; };
// how many white pixels (the number; the pale guide band is darker) the board has within r model units of p
window.__sdWhite = (p, r) => { const cv = __fdCv(), [x, y] = __sdAt(p), R = r * (cv._map(1, 0)[0] - cv._map(0, 0)[0]) * devicePixelRatio,
    n = Math.ceil(2 * R) + 1, d = cv.getContext('2d').getImageData(Math.round(x - R), Math.round(y - R), n, n).data; let w = 0;
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const o = 4 * (j * n + i);
    if ((i - R) ** 2 + (j - R) ** 2 <= R * R && d[o + 3] > 200 && Math.min(d[o], d[o + 1], d[o + 2]) > 235) w++; }
  return w; };
window.__sdLook = (pix, dots) => ({st: __fdState(), pix: pix.map(__sdPix), white: dots.map(p => __sdWhite(p, 6))});
// the board right after these pen-downs: its state, the colour at the points `pix`, the white pixels inside the dots at `dots`
window.__sdAfter = async (text, lvl, strokes, pix, dots) => { await __fdSetup(text, lvl); for (const s of strokes) __fdDraw(s); return __sdLook(pix, dots); };
// before each pen-down: which stroke is due and how many white pixels its start dot has
window.__sdSteps = async (text, lvl, strokes) => { const cv = await __fdSetup(text, lvl), st = cur().st, steps = [];
  for (const s of strokes) { steps.push({cur: st.cur, white: __sdWhite(cv._strokes[st.cur][0], 6)}); __fdDraw(s); if (st.ok) break; }
  return {steps, ok: st.ok, miss: st.miss}; };
true
"""

@pytest.fixture(params=SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def board(browser, app_url, request):
    w, h = request.param
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)   # a phone: no scrollbar beside the page
    pg.evaluate(PROBE); pg.evaluate(LOOK)
    b = Board(pg)
    b.after = lambda text, lvl, strokes, pix=(), dots=(): pg.evaluate("a => __sdAfter(...a)", [text, lvl, strokes, list(pix), list(dots)])
    b.look = lambda pix=(), dots=(): pg.evaluate("a => __sdLook(...a)", [list(pix), list(dots)])
    b.steps = lambda text, lvl, strokes: pg.evaluate("a => __sdSteps(...a)", [text, lvl, strokes])
    yield b
    assert pg.errors == [], pg.errors
    c.close()

def is_col(px, rgb, tol=10): return px[3] > 200 and all(abs(px[i] - rgb[i]) <= tol for i in range(3))
def green(px): return is_col(px, (0x13, 0x8a, 0x40))        # finished ink and the start dot
def blue(px): return is_col(px, (0x24, 0x50, 0x8f))         # fresh ink
def orange(px): return is_col(px, (0xe0, 0x8a, 0x1e))       # the arrows
def empty(px): return px[3] == 0                            # nothing drawn (the free level has no guide)
def beside(p, d=7): return [p[0] + d, p[1]]                 # inside the start dot (radius 8.5), outside ink that runs down through it (5.25 to each side)
# white pixels inside a start dot (radius 6 of its 8.5 units). A number that shows has 52 at 360×740 and 34 to 37 at 320×568;
# under the ink at most 7 (the tip of the digit beside the ink's round end: G, u), measured over every stroke of every glyph.
# The digits are drawn in the machine's `system-ui` font: where that is Inter (the coordination's test machine, 9 Dec 2026)
# the thin "1" has 33 at 360×740 and 15 at 320×568, a number under the ink at most 2. So "seen" starts at 12, not at 20.
SEEN, HIDDEN = 12, 10
NAMED = ['u', 'm', 'n', 'E']                                # the issue's examples: their second stroke starts on the first
GLYPHS = list(string.ascii_lowercase + string.ascii_uppercase + string.digits)

def test_the_number_of_the_next_stroke_is_on_top_of_the_ink(board):
    """Guided, after the first stroke of u, m, n and E is accepted: inside the start dot of the second stroke there are
    white pixels (the number), and the dot is there. Before #184 there were none for these four."""
    bad = []
    for g in NAMED:
        m = board.info(g, 1)['m']; r = board.after(g, 1, fine(m)[:1], pix=[beside(m[1][0])], dots=[m[1][0]])
        if r['st']['cur'] != 1 or r['st']['miss'] or r['white'][0] < SEEN or not green(r['pix'][0]): bad.append((g, r))
    assert not bad, bad

def test_every_stroke_that_is_due_shows_its_number(board):
    """Every letter and digit, guided, stroke by stroke as in the model: before each pen-down the start dot of the stroke
    that is due has white pixels. Before #184 that failed after a stroke for n m h r b p u, A B D E F G H M N P R T and 5."""
    bad = []
    for g in GLYPHS:
        r = board.steps(g, 1, fine(board.info(g, 1)['m']))
        if not r['ok'] or r['miss']: bad.append((g, 'not traced', r))
        bad += [(g, s) for s in r['steps'] if s['white'] < SEEN]
    assert not bad, bad

def test_the_arrows_of_the_next_stroke_are_on_top_of_the_ink(board):
    """Guided, after the arm of the u: the stem lies on the arm just drawn, and its first arrow is orange on the green
    ink. Before #184 the ink covered it (green)."""
    m = board.info('u', 1)['m']; r = board.after('u', 1, fine(m)[:1], pix=[m[1][8], m[0][len(m[0]) // 2]])
    assert orange(r['pix'][0]), r
    assert green(r['pix'][1]), r                             # the ink itself is where it was

def test_the_finished_letter_shows_no_start_dot(board):
    """All strokes green: no number at any stroke's start, only the ink that runs through it. u: beside the top of the
    stem the guide band shows, not the dot's green (in the E the top bar lies there)."""
    for g in ('u', 'E'):
        m = board.info(g, 1)['m']; starts = [s[0] for s in m]
        r = board.after(g, 1, fine(m), pix=starts + [beside(m[1][0])], dots=starts)
        assert r['st']['ok'] and not r['st']['miss'], (g, r)
        assert r['white'] == [0] * len(starts), (g, r)
        assert all(green(px) for px in r['pix'][:-1]), (g, r)
        if g == 'u': assert not green(r['pix'][-1]) and not empty(r['pix'][-1]), (g, r)

def test_the_dot_is_under_the_live_stroke_and_gone_in_the_replay(board):
    """Guided, after the arm of the u. A finger down on the start dot: its ink (blue) lies on the number. A wrong stroke
    starts the replay: the board itself draws no start dot then (the replay brings its own), as before."""
    m = board.info('u', 1)['m']; p = m[1][0]
    board.after('u', 1, fine(m)[:1])
    board.page.evaluate("p => __fdEv('pointerdown', p)", p)
    r = board.look(pix=[p, beside(p)], dots=[p])
    assert blue(r['pix'][0]) and green(r['pix'][1]), r              # the pen on the dot, the dot around it
    board.page.evaluate("p => __fdEv('pointerup', p)", p)
    across = [[p[0] - 40 + 2 * i, 130] for i in range(30)]          # a line across, far below the letter: ✗
    r = board.after('u', 1, fine(m)[:1] + [across], pix=[beside(p)], dots=[p])
    assert r['st']['miss'] == 1 and r['st']['replay'], r
    assert r['white'] == [0] and not green(r['pix'][0]), r

def test_the_dots_level_and_the_free_level_look_as_before(board):
    """Dots level (no arrows there): the number of the first stroke shows on the empty board; after the arm of the u the
    dot of the stem is there, its number under the ink as before, and no arrow on the ink. Free level: no dot, no number,
    no guide; only the child's ink. (The points of the free level lie 15 units under the middle line, on the two upright
    parts of the u: the lines of the board are drawn at every level. Half of the arm is drawn there: the whole arm
    already counts as the u at the free level, the stem lies on it.)"""
    m = board.info('u', 2)['m']; p = m[1][0]
    r = board.after('u', 2, [], pix=[beside(m[0][0])], dots=[m[0][0]])
    assert r['white'][0] >= SEEN and green(r['pix'][0]), r
    r = board.after('u', 2, fine(m)[:1], pix=[p, beside(p), m[1][8]], dots=[p])
    assert r['st']['cur'] == 1 and not r['st']['miss'], r
    assert r['white'][0] < HIDDEN and all(green(px) for px in r['pix']), r
    m = board.info('u', 3)['m']; a, b = [m[0][0][0], 65], [m[1][0][0], 65]; starts = [m[0][0], m[1][0]]
    r = board.after('u', 3, [], pix=[a, beside(a), b, beside(b)], dots=starts)
    assert r['white'] == [0, 0] and all(empty(px) for px in r['pix']), r
    arm = fine(m)[0]; r = board.after('u', 3, [arm[:len(arm) // 2]], pix=[a, beside(a), b, beside(b)], dots=starts)
    assert not r['st']['ok'] and r['white'] == [0, 0], r
    assert blue(r['pix'][0]) and all(empty(px) for px in r['pix'][1:]), r
