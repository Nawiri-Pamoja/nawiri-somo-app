"""#184 A: a correct 8 was called "wrong direction" when its upper loop was as big as the lower one.

For a closed stroke the direction was read from the sign of the enclosed area. In an 8 the two loops turn opposite ways and
nearly cancel; in the model the lower loop is a little bigger, so a child's 8 with the upper loop 20 % bigger got the ✗,
and an 8 with a lift in it nearly always. Now a closed stroke that crosses itself (decided from the stroke: its enclosed
area is small against the area of its box) is judged like an open stroke, by the order of the ink along the model.

At 360×740 and 320×568, guided (1) and dots (2). All inputs are fixed (no random numbers)."""
import pytest
from conftest import open_page
from test_writing_check import fine
from test_writing_mm import SIZES
from test_writing_fade import PROBE, Board

@pytest.fixture(params=SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def board(browser, app_url, request):
    w, h = request.param
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)   # a phone: no scrollbar beside the page
    pg.evaluate(PROBE)
    yield Board(pg)
    assert pg.errors == [], pg.errors
    c.close()

MID = 50                                                        # the middle line: the loops of the 8 cross on it
def eight(board, lvl):
    """the stroke of the model 8 and the point where it crosses itself"""
    s = fine(board.info('8', lvl)['m'])[0]; x = [p[0] for p in s if abs(p[1] - MID) < 2]
    return s, [sum(x) / len(x), MID]
def loop(s, c, f, upper=True):
    """the 8 with its upper loop (everything above the middle line) or its lower loop f times as big, about the crossing"""
    return [[c[0] + (x - c[0]) * f, c[1] + (y - c[1]) * f] if (y < MID) == upper and y != MID else [x, y] for x, y in s]
def clean(log): return log[-1]['ok'] and not log[-1]['miss']    # accepted without a ✗
def cross(log): return not log[-1]['ok'] and log[-1]['miss'] == 1 and log[-1]['cur'] == 0
CLOSED = [('o', 0), ('0', 0), ('O', 0), ('Q', 0), ('sh_circle', 0), ('a', 0), ('d', 0), ('g', 0), ('q', 0), ('b', 1), ('p', 1)]   # glyph, its closed stroke

def test_an_8_with_a_bigger_loop_is_accepted(board):
    """The model 8, its upper loop 1.2 and 1.4 times as big, and its lower loop 1.2 times as big: accepted without ✗.
    Before #184 the upper loop 1.2 and 1.4 times as big got the ✗, at both levels and sizes."""
    bad = []
    for lvl in (1, 2):
        s, c = eight(board, lvl)
        for name, ink in (('model', s), ('upper 1.2', loop(s, c, 1.2)), ('upper 1.4', loop(s, c, 1.4)), ('lower 1.2', loop(s, c, 1.2, False))):
            if not clean(board.trace('8', lvl, [ink])): bad.append((lvl, name))
    assert not bad, bad

def test_an_8_with_a_lift_is_accepted(board):
    """One lift, the second pen-down goes on where the first ended (no gap): in the middle, and at 30 % and 40 % of the
    stroke. The first piece alone does nothing, both together are the 8. Before #184 the direction was then read from
    the sign of the area of the first piece alone: ✗ in all three."""
    bad = []
    for lvl in (1, 2):
        s, c = eight(board, lvl)
        for f in (.5, .3, .4):
            k = int(len(s) * f); log = board.trace('8', lvl, [s[:k + 1], s[k:]])
            if not clean(log) or len(log) != 2 or log[0]['miss'] or log[0]['cur']: bad.append((lvl, f, log))
    assert not bad, bad

def test_an_8_drawn_backwards_gets_the_cross(board):
    """Every part the wrong way round: ✗, as before. Also with the upper loop 1.2 and 1.4 times as big (before #184 the
    sign of the area tipped there too, and the backwards 8 was accepted), and in two pieces."""
    bad = []
    for lvl in (1, 2):
        s, c = eight(board, lvl); k = len(s) // 2; back = s[::-1]
        for name, strokes in (('model', [back]), ('upper 1.2', [loop(s, c, 1.2)[::-1]]), ('upper 1.4', [loop(s, c, 1.4)[::-1]]), ('two pieces', [back[:k + 1], back[k:]])):
            log = board.trace('8', lvl, strokes)
            if not cross(log): bad.append((lvl, name, log))
    assert not bad, bad

def test_an_8_must_still_start_at_its_start(board):
    """The whole 8 the right way round, but begun at its lowest point: ✗ as before (the start rule of closed strokes stays)."""
    bad = []
    for lvl in (1, 2):
        s, c = eight(board, lvl); k = max(range(len(s)), key=lambda i: s[i][1])
        if not cross(board.trace('8', lvl, [s[k:] + s[:k + 1]])): bad.append(lvl)
    assert not bad, bad

def test_the_other_closed_strokes_backwards_still_get_the_cross(board):
    """o, 0, O, Q, the circle and the round parts of a d g q b p keep their rule (the turning direction): drawn backwards
    they get the ✗, the right way round they count. As before #184."""
    bad = []
    for g, k in CLOSED:
        for lvl in (1, 2):
            s = fine(board.info(g, lvl)['m'])
            back = board.trace(g, lvl, s[:k] + [s[k][::-1]])[-1]
            if back['ok'] or back['miss'] != 1 or back['cur'] != k: bad.append((g, lvl, 'backwards', back))
            right = board.trace(g, lvl, s[:k + 1])[-1]
            if right['miss'] or not (right['ok'] or right['cur'] > k): bad.append((g, lvl, 'right way', right))
    assert not bad, bad

def test_only_the_8_counts_as_a_stroke_that_crosses_itself(board):
    """Decided from the stroke, not from the character: of all closed strokes (ends less than 14 units apart, as in
    rightWay()) of all glyphs and shapes only the 8 has a small enclosed area against its box; the others are the list above."""
    got = board.page.evaluate(r"""() => { const out = [];
      Object.keys(HW).forEach(k => HW[k].strokes.forEach((s0, i) => { const s = resample(s0, 3), a = s[0], e = s[s.length - 1];
        if (s.length >= 6 && Math.hypot(a[0] - e[0], a[1] - e[1]) < 14) out.push([k, i, crossed(s, shoelace(s))]); }));
      return out; }""")
    assert sorted((g, k) for g, k, x in got if x) == [('8', 0)]
    assert sorted((g, k) for g, k, x in got if not x) == sorted(CLOSED + [('sh_circle', 1)])
