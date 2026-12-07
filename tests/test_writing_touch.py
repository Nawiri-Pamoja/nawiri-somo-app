"""#181: tracing with a child's real hand, in millimetres on the screen at 360×740 and 320×568 (1 mm = 6.3 CSS px).

A. One finger draws: a second finger or the palm on the board does not throw the stroke away.
B. Ink on the stroke just accepted belongs to that stroke: after a lift in the middle of a stroke the rest is not judged
   as the next stroke (C: also when the next stroke is the dot of "i" or "j").
D. Three taps bring the replay of the stroke that is due, not ▶.

All inputs are fixed (no random numbers). Events are pointer events straight on the board, as in test_writing_check.py,
with their pointerId; the first pointer that is down alone is the primary one, as on a real touch screen."""
import math, pytest
from conftest import open_page
from test_writing_check import fine, resample
from test_writing_mm import SIZES, PX_MM, plen

PROBE = r"""
window.__tpSetup = async (text, lvl) => {
  ctx = {av: '🦁', name: 'T'}; if (!P()) mkP('en', 'A');
  startSession({id: null}, [Object.assign({t: 'write', text, lvl, noDemo: true}, SHAPES[text] ? {shape: text} : {}), {t: 'meet', it: I('ani_dog')}]);
  await wait(20); return [...document.querySelectorAll('#exb .wcv')].pop();
};
window.__tpCv = () => [...document.querySelectorAll('#exb .wcv')].pop();
window.__tpInfo = async (text, lvl) => { const cv = await __tpSetup(text, lvl), sc = cv._map(1, 0)[0] - cv._map(0, 0)[0], o = cv._map(0, 0);
  return {m: cv._strokes, sc, x0: -o[0] / sc, y0: -o[1] / sc, w: cv.clientWidth / sc, h: cv.clientHeight / sc}; };
window.__tpState = () => { const st = cur().st;
  return {ok: st.ok, miss: st.miss, cur: st.cur, fails: st.fails, ink: st.ink.length, replay: __tpCv()._replay(),
    next: getComputedStyle(document.querySelector('#exb .wnext')).display !== 'none'}; };
// events: [d|m|u|c, pointerId, x, y] in model units ('x': the pointer is gone without a pen-up, nothing is sent)
window.__tpDown = new Set(); window.__tpPrim = null;
window.__tpMore = (evs, check) => { const cv = __tpCv(), T = {d: 'pointerdown', m: 'pointermove', u: 'pointerup', c: 'pointercancel'};
  for (const [t, id, x, y] of evs) { if (cur().st.ok) break; const [px, py] = cv._map(x, y), r = cv.getBoundingClientRect();   // the board may move when ▶ appears
    if (t === 'd') { if (!__tpDown.size) __tpPrim = id; __tpDown.add(id); }
    if (t !== 'x') cv.dispatchEvent(new PointerEvent(T[t], {clientX: r.left + px, clientY: r.top + py, pointerId: id, bubbles: true, cancelable: true, isPrimary: id === __tpPrim, pointerType: 'touch'}));
    if (t !== 'd' && t !== 'm') __tpDown.delete(id); }
  if (check && cur().st && !cur().st.ok && cur().lvl === 3) WR.check();   // the free level: ✓
  return __tpState(); };
window.__tpPlay = async (text, lvl, evs, check) => { await __tpSetup(text, lvl); __tpDown.clear(); return __tpMore(evs, check); };
true
"""

class Board:
    def __init__(self, page): self.page = page; self.cache = {}
    def info(self, text, lvl=1):
        """the model strokes, the board's edges in model units, and how many model units 1 mm on the screen is"""
        if (text, lvl) not in self.cache:
            i = self.page.evaluate("([t, l]) => __tpInfo(t, l)", [text, lvl]); i['mm'] = PX_MM / i['sc']; self.cache[(text, lvl)] = i
        return self.cache[(text, lvl)]
    def play(self, text, lvl, evs, check=False): return self.page.evaluate("([t, l, e, c]) => __tpPlay(t, l, e, c)", [text, lvl, evs, check])
    def more(self, evs): return self.page.evaluate("e => __tpMore(e)", evs)
    def replay_over(self): self.page.wait_for_function("() => !__tpCv()._replay()"); self.page.wait_for_timeout(600)   # and its last picture

@pytest.fixture(params=SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def board(browser, app_url, request):
    w, h = request.param
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
    pg.evaluate(PROBE)
    yield Board(pg)
    assert pg.errors == [], pg.errors
    c.close()

# ---------- drawings as events ----------
def pen(s, pid=1):
    """one pen-down of pointer pid along s"""
    return [['d', pid] + list(s[0])] + [['m', pid] + list(p) for p in s[1:]] + [['u', pid] + list(s[-1])]
def write(strokes, pid=1): return [e for s in fine(strokes) for e in pen(s, pid)]
def tap(p, pid=1): return pen([p], pid)
def part(s, a, b):
    """the stroke from length a to length b (model units)"""
    out, t = [], 0
    for i in range(1, len(s)):
        p, q = s[i - 1], s[i]; l = math.dist(p, q)
        for u in (a, b):
            if l > 0 and t <= u < t + l: f = (u - t) / l; out.append([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f])
        if a < t + l < b: out.append(list(q))
        t += l
    return out + ([list(s[-1])] if b >= plen(s) else [])
def cut(s, f, gap=0):
    """the stroke in two pieces, lifted at the share f of its length; gap units are missing after the lift"""
    L = plen(s); return [part(s, 0, f * L), part(s, f * L + gap, L)]
def corner(i, d=8): return [i['x0'] + i['w'] - d / i['sc'], i['y0'] + i['h'] - d / i['sc']]   # the lower right corner of the board
def good(r): return r['ok'] and not r['miss'] and not r['fails']                             # accepted without ✗

# ================= A. a second finger or the palm =================
LETTERS = ['a', 'm', 'l', '8', 'mama']

def second_touch(i, kind):
    """the whole text written by pointer 1, with pointer 2 on the board"""
    evs = write(i['m']); c = corner(i); mid = len(pen(fine(i['m'])[0])) // 2
    if kind == 'tap': return evs[:mid] + tap(c, 2) + evs[mid:]                               # (a) a short tap in the middle of the first stroke
    if kind == 'stays': return evs[:mid] + [['d', 2] + c] + evs[mid:] + [['u', 2] + c]       # (b) comes down in the middle and stays
    out = [['d', 2] + c]                                                                     # (c) lies there from the start and moves a little
    for n, e in enumerate(evs):
        out.append(e)
        if n % 4 == 3: d = (2 if n % 8 == 3 else -2) / i['sc']; out.append(['m', 2, c[0] + d, c[1] - d])   # ±2 px
    return out + [['u', 2] + c]

@pytest.mark.parametrize('kind', ['tap', 'stays', 'lies'])
def test_a_second_touch_does_not_throw_the_stroke_away(board, kind):   # before #181: every one of these failed
    bad = []
    for g in LETTERS:
        for lvl in (1, 2, 3):
            i = board.info(g, lvl); r = board.play(g, lvl, second_touch(i, kind), True)
            if not good(r): bad.append((g, lvl, r))
    assert not bad, bad

def test_the_hand_may_come_down_together_with_the_finger(board):
    """Pointer 2 comes down when pointer 1 has not moved 3 mm yet (it takes the pen), and stays: the one that moves draws."""
    bad = []
    for g in LETTERS:
        for lvl in (1, 2, 3):
            i = board.info(g, lvl); evs = write(i['m']); c = corner(i)
            r = board.play(g, lvl, evs[:1] + [['d', 2] + c] + evs[1:] + [['u', 2] + c], True)
            if not good(r): bad.append((g, lvl, r))
    assert not bad, bad

def test_after_the_lift_another_finger_can_draw(board):
    for lvl in (1, 2, 3):
        i = board.info('m', lvl); evs = [e for n, s in enumerate(fine(i['m'])) for e in pen(s, 1 + n % 2)]
        assert good(board.play('m', lvl, evs, True)), lvl

def test_only_the_pen_up_of_the_drawing_finger_ends_the_stroke(board):
    """A pointercancel or pointerup of the other pointer in the middle of the stroke: the stroke goes on."""
    for lvl in (1, 2):
        i = board.info('l', lvl); evs = write(i['m']); c = corner(i); mid = len(evs) // 2
        for end in ('u', 'c'):
            r = board.play('l', lvl, evs[:3] + [['d', 2] + c] + evs[3:mid] + [[end, 2] + c] + evs[mid:])
            assert good(r), (lvl, end, r)

def test_a_lost_pen_up_does_not_leave_the_board_dead(board):
    """Pointer 1 draws and disappears without pointerup or pointercancel. The next first touch draws."""
    for lvl in (1, 2, 3):
        i = board.info('l', lvl); half = pen(fine(i['m'])[0])[:20]
        r = board.play('l', lvl, half + [['x', 1, 0, 0]] + write(i['m'], 3), True)
        assert good(r), (lvl, r)

# ================= B. a lift in the middle of a stroke =================
def lifted(i, k, f, gap):
    """the text with stroke k drawn in two pieces"""
    return write([p for n, s in enumerate(i['m']) for p in (cut(s, f, gap * i['mm']) if n == k else [s])])

def test_the_rest_of_a_round_part_is_not_judged_as_the_stem(board):   # before #181: e.g. "a" cut at 65 % got the ✗
    bad = []
    for g, k in (('a', 0), ('d', 0), ('g', 0), ('q', 0), ('E', 1), ("ng'", 2)):   # the round part; the top bar of E; the g of ng'
        for lvl in (1, 2):
            i = board.info(g, lvl)
            for f in (.5, .65, .8):
                for gap in (0, 2):
                    r = board.play(g, lvl, lifted(i, k, f, gap))
                    if not good(r): bad.append((g, lvl, f, gap, r))
    assert not bad, (len(bad), bad)

def test_the_round_part_again_is_no_cross_and_no_a(board):
    for lvl in (1, 2):
        i = board.info('a', lvl); m = fine(i['m'])
        r = board.play('a', lvl, pen(m[0]) + pen(m[0]))
        assert (r['cur'], r['miss'], r['ok'], r['ink']) == (1, 0, False, 0), (lvl, r)      # joined the accepted ink, the stem is still due
        r = board.more(pen(m[0]) + pen(m[1]))
        assert good(r), (lvl, r)                                                          # … and then the stem finishes the "a"

def test_ink_on_neither_stroke_is_still_wrong(board):
    for lvl in (1, 2):
        i = board.info('a', lvl); m = fine(i['m']); y = 125                               # a line across the board under the letter
        across = resample([[i['x0'] + 4, y], [i['x0'] + i['w'] - 4, y]])
        r = board.play('a', lvl, pen(m[0]) + pen(across))
        assert (r['cur'], r['miss'], r['ok']) == (1, 1, False) and r['replay'], (lvl, r)

def test_the_stem_drawn_upwards_is_still_wrong(board):
    """The stem of "a" lies on its round part. Drawn the wrong way it keeps its ✗ and the replay (it is the stroke that is
    due, not a rest of the round part)."""
    for g in 'adgq':
        for lvl in (1, 2):
            i = board.info(g, lvl); m = fine(i['m'])
            r = board.play(g, lvl, pen(m[0]) + pen(m[1][::-1]))
            assert (r['cur'], r['miss'], r['ok']) == (1, 1, False) and r['replay'], (g, lvl, r)

# ================= C. the rest of a stem and the dot of i and j =================
def test_the_rest_of_a_stem_is_not_judged_as_the_dot(board):   # before #181: e.g. "i" cut at 70 % got the ✗
    bad = []
    for g in 'ij':
        for lvl in (1, 2):
            i = board.info(g, lvl)
            for f in (.5, .6, .7):
                r = board.play(g, lvl, lifted(i, 0, f, 0))
                if not good(r): bad.append((g, lvl, f, r))
    assert not bad, bad

def test_the_dot_is_still_needed_and_a_tap_far_away_is_still_wrong(board):
    for lvl in (1, 2):
        i = board.info('i', lvl); m = fine(i['m'])
        r = board.play('i', lvl, pen(m[0]) + pen(m[0][5:]))                                # a second line along the stem
        assert (r['cur'], r['miss'], r['ok']) == (1, 0, False), (lvl, r)
        r = board.more(tap(m[1][0]))                                                      # a tap on the dot is the dot
        assert good(r), (lvl, r)
        r = board.play('i', lvl, pen(m[0]) + tap(corner(i)))                              # a tap at the bottom of the board
        assert (r['cur'], r['miss'], r['ok']) == (1, 1, False) and r['replay'] and not r['next'], (lvl, r)

# ================= D. three taps bring the replay, not ▶ =================
def spots(i): return {'start dot': i['m'][0][0], 'corner': corner(i)}

def test_three_taps_replay_the_stroke_and_do_not_show_the_way_on(board):   # before #181: three taps showed ▶
    for g in ('l', 'a'):
        for lvl in (1, 2):
            i = board.info(g, lvl)
            for name, p in spots(i).items():
                r = board.play(g, lvl, tap(p) + tap(p))
                assert not r['replay'] and not r['next'] and r['ink'] == 2, (g, lvl, name, r)
                r = board.more(tap(p))
                assert r['replay'] and not r['next'], (g, lvl, name, r)                   # the replay runs, no ▶
                assert (r['miss'], r['cur'], r['ink'], r['ok']) == (0, 0, 0, False), (g, lvl, name, r)   # no miss, the taps leave no ink
                board.replay_over()
                r = board.more(tap(p) + tap(p))
                assert not r['replay'] and not r['next'], (g, lvl, name, r)
                r = board.more(tap(p))
                assert r['replay'] and r['next'] and r['miss'] == 0, (g, lvl, name, r)    # the second replay brings ▶ as well
    board.page.click('#exb .wnext'); board.page.wait_for_timeout(100)
    assert board.page.evaluate("() => ses.i") == 1                                        # ▶ goes on

def test_a_tap_that_stops_the_replay_is_not_counted(board):
    for lvl in (1, 2):
        i = board.info('l', lvl); p = i['m'][0][0]
        r = board.play('l', lvl, tap(p) * 3); assert r['replay'], (lvl, r)
        r = board.more(tap(p)); assert not r['replay'] and not r['next'], (lvl, r)         # #89: it stops the replay
        r = board.more(tap(p) * 2); assert not r['replay'] and not r['next'], (lvl, r)     # two taps: not three yet
        r = board.more(tap(p)); assert r['replay'] and r['next'], (lvl, r)

def test_a_stroke_sets_the_taps_back(board):
    for lvl in (1, 2):
        i = board.info('l', lvl); p = i['m'][0][0]; bit = part(i['m'][0], 0, 4 * i['mm'])   # 4 mm along the line
        r = board.play('l', lvl, tap(p) * 2 + pen(bit) + tap(p))
        assert not r['replay'] and not r['next'] and (r['cur'], r['miss']) == (0, 0), (lvl, r)
        r = board.more(tap(p)); assert not r['replay'], (lvl, r)                          # tap 2 since the stroke
        r = board.more(tap(p)); assert r['replay'] and not r['next'], (lvl, r)

def test_three_short_strokes_still_show_the_way_on(board):   # #180: the child tried to draw
    for lvl in (1, 2):
        i = board.info('l', lvl); bit = part(i['m'][0], 0, 4 * i['mm'])
        r = board.play('l', lvl, pen(bit) * 2); assert not r['next'], (lvl, r)
        r = board.more(pen(bit))
        assert r['next'] and not r['replay'] and (r['cur'], r['miss']) == (0, 0), (lvl, r)

def test_an_accepted_stroke_sets_taps_and_replays_back(board):
    for lvl in (1, 2):
        i = board.info('a', lvl); m = fine(i['m']); p = i['m'][0][0]
        r = board.play('a', lvl, tap(p) * 3); assert r['replay'], (lvl, r)                 # the first replay
        board.replay_over()
        r = board.more(tap(p) * 2 + pen(m[0])); assert r['cur'] == 1 and not r['next'], (lvl, r)
        r = board.more(tap(corner(i)) * 2); assert not r['replay'], (lvl, r)               # the count started again
        r = board.more(tap(corner(i))); assert r['replay'] and not r['next'], (lvl, r)     # and this is a first replay again: no ▶

def test_when_a_dot_is_due_a_tap_is_judged_as_before(board):
    for lvl in (1, 2):
        i = board.info('i', lvl); m = fine(i['m']); dot = m[1][0]
        r = board.play('i', lvl, pen(m[0]) + tap([dot[0] + 2 * i['mm'], dot[1]]))          # 2 mm beside the dot
        assert good(r), (lvl, r)
        far = [dot[0] + 12 * i['mm'], dot[1]]                                              # 12 mm beside it: three times ✗, then ▶ (as before)
        log = [board.play('i', lvl, pen(m[0]) + tap(far))] + [board.more(tap(far)) for _ in range(2)]
        assert [(r['miss'], r['next']) for r in log] == [(1, False), (2, False), (3, True)], (lvl, log)
