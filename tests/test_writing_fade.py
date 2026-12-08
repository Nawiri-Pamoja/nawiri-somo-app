"""#183: a traced stroke that did not count fades and no longer counts with the next try.

Before, the blue line of a try without effect stayed on the board, was judged together with the next try and turned green
with it: two or three lines side by side shown as a correct letter. Now it fades in about a second and the next pen-down is
judged on its own, unless it goes on where the last one ended (a broken stroke: within 8 mm of that end and nearer to it
than to the start dot of the stroke that is due).

In millimetres on the screen at 360×740 and 320×568 (1 mm = 6.3 CSS px = 6.3 / sc model units), guided and dots.
All inputs are fixed (no random numbers); nothing waits for a moment in the fade, only for its end."""
import math, string, pytest
from conftest import open_page
from test_writing_check import fine, one_go, resample
from test_writing_mm import SIZES, GLYPHS, SHAPES, PX_MM, plen, moved
from test_writing_touch import part

PROBE = r"""
window.__fdSetup = async (text, lvl) => {
  ctx = {av: '🦁', name: 'T'}; if (!P()) mkP('en', 'A');
  startSession({id: null}, [Object.assign({t: 'write', text, lvl, noDemo: true}, SHAPES[text] ? {shape: text} : {}), {t: 'meet', it: I('ani_dog')}]);
  await wait(20); return __fdCv();
};
window.__fdCv = () => [...document.querySelectorAll('#exb .wcv')].pop();
window.__fdInfo = async (text, lvl) => { const cv = await __fdSetup(text, lvl), sc = cv._map(1, 0)[0] - cv._map(0, 0)[0], o = cv._map(0, 0);
  return {m: cv._strokes, sc, x0: -o[0] / sc, y0: -o[1] / sc, w: cv.clientWidth / sc, h: cv.clientHeight / sc}; };
window.__fdEv = (type, p) => { const cv = __fdCv(), r = cv.getBoundingClientRect(), [x, y] = cv._map(p[0], p[1]);
  cv.dispatchEvent(new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 1, bubbles: true, cancelable: true, isPrimary: true, pointerType: 'touch'})); };
window.__fdDraw = pts => { __fdEv('pointerdown', pts[0]); for (const p of pts.slice(1)) __fdEv('pointermove', p); __fdEv('pointerup', pts[pts.length - 1]); };
// pens: the pen-downs in the accepted (green) ink; ink: the pen-downs still waiting
window.__fdState = () => { const st = cur().st;
  return {ok: st.ok, miss: st.miss, cur: st.cur, pens: (st.ok ? st.ink : st.done).length, ink: st.ok ? 0 : st.ink.length, fade: !!st.fade,
    replay: __fdCv()._replay(), next: getComputedStyle(document.querySelector('#exb .wnext')).display !== 'none'}; };
// the state after each pen-down (stops when the letter is done)
window.__fdMore = strokes => { const log = []; for (const s of strokes) { __fdDraw(s); log.push(__fdState()); if (log[log.length - 1].ok) break; } return log; };
window.__fdTrace = async (text, lvl, strokes) => { await __fdSetup(text, lvl); return __fdMore(strokes); };
// the colour of the board at a point (model units)
window.__fdPix = p => { const cv = __fdCv(), [x, y] = cv._map(p[0], p[1]), k = cv.width / cv.clientWidth;
  return [...cv.getContext('2d').getImageData(Math.round(x * k), Math.round(y * k), 1, 1).data]; };
window.__fdInk = p => { const [r, g, b, a] = __fdPix(p); return a > 200 && b > r + 60 && b > g + 30; };   // the blue of fresh ink (#24508f)
true
"""

class Board:
    def __init__(self, page): self.page = page; self.cache = {}; self.wide = page.viewport_size['width'] >= 360
    def info(self, text, lvl=1):
        """the model strokes, the board's edges in model units, and how many model units 1 mm on the screen is"""
        if (text, lvl) not in self.cache:
            i = self.page.evaluate("([t, l]) => __fdInfo(t, l)", [text, lvl]); i['mm'] = PX_MM / i['sc']; self.cache[(text, lvl)] = i
        return self.cache[(text, lvl)]
    def trace(self, text, lvl, strokes): return self.page.evaluate("([t, l, s]) => __fdTrace(t, l, s)", [text, lvl, [s for s in strokes if s]])
    def more(self, strokes): return self.page.evaluate("s => __fdMore(s)", strokes)
    def beside(self, text, lvl, k=0, side=1):
        """stroke k drawn beside its line: too far to count, too near for a ✗ (5.5 mm at 360 px, 4.5 mm at 320 px)"""
        i = self.info(text, lvl); return moved(fine(i['m'])[k], side * (5.5 if self.wide else 4.5) * i['mm'])
    def faded(self, p, clean):
        """waits for the end of the fade: the board at p looks as it did before the ink"""
        self.page.wait_for_function("([p, c]) => __fdPix(p).join() === c.join()", arg=[p, clean], timeout=5000)

@pytest.fixture(params=SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def board(browser, app_url, request):
    w, h = request.param
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)   # a phone: no scrollbar beside the page
    pg.evaluate(PROBE)
    yield Board(pg)
    assert pg.errors == [], pg.errors
    c.close()

def pairs(glyphs=GLYPHS): return [(g, lvl) for g in glyphs for lvl in (1, 2)]
def silent(r): return (r['cur'], r['miss'], r['ok'], r['pens']) == (0, 0, False, 0)   # a pen-down without any effect
def alone(r): return (r['ok'] or r['cur'] >= 1) and r['pens'] == 1 and not r['miss']     # the stroke counted, and the green ink is one pen-down
ROUND = list('oadgqOQ08') + ['sh_circle']                                             # a new try starts where the failed one ended
LOWER = list(string.ascii_lowercase) + SHAPES                                         # what a child traces first

# ================= a try that did not count is not part of the letter =================
def test_a_try_beside_the_line_is_not_in_the_accepted_stroke(board):
    """Every glyph, guided and dots: the first stroke once beside its line (no reaction, no ✗), then on the line. The
    stroke is accepted and the green ink holds one pen-down. Before #183 both lines turned green, in every case.
    Where the try "beside" counts by itself it is not this situation, and the case is left out: a line that runs across is
    only moved along itself (T, the line across), and the guided 4 takes it. At least 140 of the 152 must be in."""
    bad, n = [], 0
    for g, lvl in pairs():
        log = board.trace(g, lvl, [board.beside(g, lvl), fine(board.info(g, lvl)['m'])[0]])
        if not silent(log[0]): continue
        n += 1
        if not (log[0]['ink'] == 1 and log[0]['fade'] and alone(log[1])): bad.append((g, lvl, log))
    assert not bad, (len(bad), bad)
    assert n >= 140, n

def test_two_tries_beside_the_line_then_one_on_it(board):
    """Left of the line, right of it, then on it (a–z and the shapes): the third try is accepted and is alone in the
    result. Before #183: three green lines. Left out where a try beside the line counts by itself (see above). Known and
    wanted by the rule: for e and v the second try starts within 8 mm of where the first one ended, and nearer to that
    end than to the start dot, so it goes on with it and both are judged together, as before."""
    bad, joined, n = [], set(), 0
    for g, lvl in pairs(LOWER):
        log = board.trace(g, lvl, [board.beside(g, lvl, 0, -1), board.beside(g, lvl, 0, 1), fine(board.info(g, lvl)['m'])[0]])
        if not silent(log[0]): continue
        if not silent(log[1]): joined.add(g); continue
        n += 1
        if not alone(log[2]): bad.append((g, lvl, log))
    assert not bad, (len(bad), bad)
    assert joined <= {'e', 'v'}, joined
    assert n >= 55, n

def test_a_new_try_of_a_round_stroke_is_not_a_continuation(board):
    """A round stroke ends where it starts, so the next try starts within 8 mm of where the failed one ended. It is nearer
    to the start dot than to that end: a new try, judged on its own (here 1 mm beside the line)."""
    bad = []
    for g, lvl in pairs(ROUND):
        i = board.info(g, lvl); f = fine(i['m']); again = moved(f[0], i['mm'])
        assert math.dist(board.beside(g, lvl)[-1], again[0]) < 8 * i['mm'], (g, lvl)          # the condition "within 8 mm" alone would keep the old ink
        log = board.trace(g, lvl, [board.beside(g, lvl), again])
        if not (silent(log[0]) and log[1]['cur'] >= 1 and log[1]['pens'] == 1 and not log[1]['miss']): bad.append((g, lvl, log))
    assert not bad, bad

def test_a_tap_is_not_in_the_accepted_stroke_either(board):   # before #183: a green dot in the corner of the board
    for g in ('l', 'a'):
        for lvl in (1, 2):
            i = board.info(g, lvl); f = fine(i['m']); c = [i['x0'] + i['w'] - 8 / i['sc'], i['y0'] + i['h'] - 8 / i['sc']]
            log = board.trace(g, lvl, [[c], f[0]])
            assert silent(log[0]) and log[0]['fade'], (g, lvl, log)
            assert log[1]['cur'] >= 1 and log[1]['pens'] == 1 and not log[1]['miss'], (g, lvl, log)

# ================= the exception: a broken stroke goes on =================
def test_the_stroke_goes_on_within_8_mm_of_where_it_stopped(board):
    """The first quarter of a long line, then the rest: started 7 mm further on, both pieces are kept; 9 mm further on,
    the first piece is dropped (the rest alone is no stroke)."""
    for lvl in (1, 2):
        i = board.info('l', lvl); s = fine(i['m'])[0]; L = plen(s); mm = i['mm']
        assert L > 20 * mm, (lvl, L / mm)
        for gap, kept in ((7, 2), (9, 1)):
            log = board.trace('l', lvl, [part(s, 0, L / 4), part(s, L / 4 + gap * mm, L)])
            assert silent(log[0]) and log[0]['ink'] == 1, (lvl, gap, log)
            assert log[1]['pens'] + log[1]['ink'] == kept and not log[1]['miss'], (lvl, gap, log)
        log = board.trace('l', lvl, [part(s, 0, L / 4), part(s, L / 4 + 9 * mm, L), s])      # … and the whole line after that counts alone
        assert log[2]['ok'] and log[2]['pens'] == 1 and not log[2]['miss'], (lvl, log)

# ================= side effects: what counted before still counts =================
def pieces(s, cuts, gap):
    """the stroke lifted at the shares `cuts` of its length; after each lift `gap` units are missing"""
    L = plen(s); out, a = [], 0
    for c in cuts: out.append(part(s, a, c * L)); a = c * L + gap
    return [p for p in out + [part(s, a, L)] if p]

def test_a_broken_stroke_is_accepted_as_before(board):
    """Every stroke of a–z and of the shapes, at dots (the stricter level), lifted once in the middle (nothing missing, 2 mm missing)
    or twice (at one and at two thirds, 3 mm missing each time), and the round part of a d g q lifted at 65 % with 2 mm
    missing (#181): the letter is accepted without ✗, as before #183. Each piece alone has no effect and starts to fade;
    the next one goes on with it.
    Known, the one case that counted before and does not now (measured over every glyph and stroke, 2,538 cases per
    size): the e lifted at about two thirds with a gap. There its curve passes its own start dot, so the next pen-down
    is nearer to the start dot than to where the finger lifted: a new try by the rule, and the rest alone is no e."""
    cases = [('once', (.5,), 0), ('once 2 mm', (.5,), 2), ('twice 3 mm', (1 / 3, 2 / 3), 3)]
    bad = []
    for g, lvl in [(g, 2) for g in LOWER] + [('e', 1), ('a', 1)]:
        i = board.info(g, lvl); f = fine(i['m'])
        for k, s in enumerate(f):
            if len(s) < 2: continue
            for name, cuts, gap in cases + ([('at 65 %', (.65,), 2)] if k == 0 and g in 'adgq' else []):
                r = board.trace(g, lvl, [p for n, t in enumerate(f) for p in (pieces(t, cuts, gap * i['mm']) if n == k else [t])])[-1]
                if not r['ok'] or r['miss']: bad.append((g, lvl, k, name))
    assert {(g, k, name) for g, lvl, k, name in bad} <= {('e', 0, 'twice 3 mm')}, bad

def wriggly(s, r):
    """the stroke in one pen-down by a slow finger: at a quarter, the middle and three quarters it stops and wriggles
    within r units around the place (fixed directions)"""
    L = plen(s); out = part(s, 0, L / 4)
    for k in (1, 2, 3):
        p = out[-1]; out += [[p[0] + r * math.cos(a), p[1] + r * math.sin(a)] for a in (0, 2.2, 4.4, 1.1, 3.3, 5.5)] + [p] + part(s, k * L / 4, (k + 1) * L / 4)
    return out

def test_a_slow_stroke_with_pauses_is_accepted(board):   # no limit on the length of ink (decided in #183)
    bad = []
    for g, lvl in pairs():
        i = board.info(g, lvl); r = board.trace(g, lvl, [wriggly(s, i['mm']) if len(s) > 1 else s for s in fine(i['m'])])[-1]
        if not r['ok'] or r['miss']: bad.append((g, lvl, r))
    assert not bad, (len(bad), bad)

def test_one_movement_after_a_try_beside_the_line(board):   # #84: the letter without lifting the finger, alone in the result
    bad = []
    for g in 'abghmnpqr':
        for lvl in (1, 2):
            log = board.trace(g, lvl, [board.beside(g, lvl), resample(one_go(board.info(g, lvl)['m']))])
            if not (silent(log[0]) and log[1]['ok'] and log[1]['pens'] == 1 and not log[1]['miss']): bad.append((g, lvl, log))
    assert not bad, bad

# ================= the fade on the board =================
def test_the_ink_is_gone_after_the_fade_and_the_next_stroke_counts(board):
    for lvl in (1, 2):
        i = board.info('l', lvl); f = fine(i['m']); b = board.beside('l', lvl); p = b[len(b) * 2 // 5]   # a point on the missed line
        board.page.evaluate("([t, l]) => __fdSetup(t, l)", ['l', lvl])
        clean = board.page.evaluate("p => __fdPix(p)", p)
        log, ink = board.page.evaluate("([s, p]) => [__fdMore([s]), __fdInk(p)]", [b, p])
        assert silent(log[0]) and log[0]['fade'] and ink, (lvl, log, ink)                              # right after the pen-up it is still there
        board.faded(p, clean)
        assert board.page.evaluate("() => __fdState()")['ink'] == 1, lvl                               # no symbol, no ✗: nothing else happened
        board.page.evaluate("() => render()")                                                          # the screen drawn again does not bring it back
        assert board.page.evaluate("p => __fdPix(p)", p) == clean, lvl
        r = board.more([f[0]])[-1]
        assert r['ok'] and r['pens'] == 1 and not r['miss'], (lvl, r)

def test_a_touch_during_the_fade(board):
    for lvl in (1, 2):
        i = board.info('l', lvl); s = fine(i['m'])[0]; L = plen(s); b = board.beside('l', lvl); p = b[len(b) * 2 // 5]
        # a new try while the old one fades: the old ink is gone at once, the new stroke counts alone
        board.page.evaluate("([t, l]) => __fdSetup(t, l)", ['l', lvl]); clean = board.page.evaluate("p => __fdPix(p)", p)
        board.more([b]); board.page.wait_for_timeout(400)
        board.page.evaluate("p => __fdEv('pointerdown', p)", s[0])
        assert board.page.evaluate("p => __fdPix(p)", p) == clean, lvl
        r = board.page.evaluate("s => { for (const p of s.slice(1)) __fdEv('pointermove', p); __fdEv('pointerup', s[s.length - 1]); return __fdState(); }", s)
        assert r['ok'] and r['pens'] == 1 and not r['miss'], (lvl, r)
        # going on while the first piece fades: it is shown fully again and both pieces count
        a, rest = part(s, 0, .4 * L), part(s, .4 * L, L); q = a[len(a) // 2]
        log = board.trace('l', lvl, [a]); assert silent(log[0]) and log[0]['fade'], (lvl, log)
        board.page.wait_for_timeout(400)
        board.page.evaluate("p => __fdEv('pointerdown', p)", rest[0])
        assert board.page.evaluate("p => __fdInk(p)", q), lvl
        r = board.page.evaluate("s => { for (const p of s.slice(1)) __fdEv('pointermove', p); __fdEv('pointerup', s[s.length - 1]); return __fdState(); }", rest)
        assert r['ok'] and r['pens'] == 2 and not r['miss'], (lvl, r)

# ================= not at the free level and not in "copy" =================
def test_free_writing_and_copy_keep_every_stroke(board):
    for lvl in (3, 'copy'):
        i = board.info('mama', lvl); f = fine(i['m'])
        board.page.evaluate("([t, l]) => __fdSetup(t, l)", ['mama', lvl])
        log = board.more(f[:2])
        assert [(r['ink'], r['fade'], r['ok']) for r in log] == [(1, False, False), (2, False, False)], (lvl, log)
        board.page.wait_for_timeout(1300)
        st = board.page.evaluate("() => __fdState()")
        assert (st['ink'], st['fade']) == (2, False), (lvl, st)
        assert all(board.page.evaluate("p => __fdInk(p)", s[len(s) // 2]) for s in f[:2]), lvl
