"""The tracing board accepts correct writing (also shaky), and gently rejects wrong direction, scribbles and wrong position."""
import random, pytest

def draw(pg, pts):
    r = pg.evaluate("()=>{const c=[...document.querySelectorAll('#exb .wcv')].pop().getBoundingClientRect();return [c.x,c.y]}")
    m = [pg.evaluate("([x,y])=>[...document.querySelectorAll('#exb .wcv')].pop()._map(x,y)", p) for p in pts]
    pg.mouse.move(r[0] + m[0][0], r[1] + m[0][1]); pg.mouse.down()
    for q in m[1:]: pg.mouse.move(r[0] + q[0], r[1] + q[1])
    pg.mouse.up(); pg.wait_for_timeout(60)

def setup(pg, text, lvl):
    pg.evaluate("([t,l])=>{ctx={av:'🦁',name:'T'};if(!P())mkP('en','A');startSession({id:null},[{t:'write',text:t,lvl:l,noDemo:true},{t:'meet',it:I('ani_dog')}]);}", [text, lvl])
    pg.wait_for_timeout(700)
    return pg.evaluate("()=>[...document.querySelectorAll('#exb .wcv')].pop()._strokes")

def state(pg):
    return pg.evaluate("()=>view==='ses'?{i:ses.i,miss:cur().st?cur().st.miss:0,fails:cur().st?cur().st.fails:0}:{i:-1}")

@pytest.mark.parametrize('ch', ['a', 'm', 'k', 'i', 'e', 's', 'g', 'A', '5', '8', "ng'"])
def test_guided_tracing_accepts_correct_strokes(page, ch):
    for s in setup(page, ch, 1): draw(page, s); page.wait_for_timeout(80)
    page.wait_for_timeout(900)
    assert state(page)['i'] == 1

def test_wrong_direction_is_shown_again(page):
    st = setup(page, 'a', 1); draw(page, st[0][::-1]); page.wait_for_timeout(200)
    s = state(page); assert s['i'] == 0 and s['miss'] >= 1

def test_scribble_is_rejected(page):
    setup(page, 'l', 1); draw(page, [[-5, 140], [60, 140], [60, 10]]); page.wait_for_timeout(200)
    assert state(page)['miss'] >= 1

def test_free_writing_shifted_sideways_is_fine(page):
    for s in setup(page, 'd', 3): draw(page, [[x + 25, y] for x, y in s])
    page.wait_for_timeout(900)
    assert state(page)['i'] == 1

def test_free_writing_off_the_lines_is_not_accepted(page):
    for s in setup(page, 'd', 3): draw(page, [[x + 25, y - 45] for x, y in s])
    page.evaluate("()=>WR.check()"); page.wait_for_timeout(300)
    s = state(page); assert s['i'] == 0 and s['fails'] >= 1

def test_word_tracing_and_copying(page):
    for s in setup(page, 'mama', 2): draw(page, s)
    page.wait_for_timeout(900); assert state(page)['i'] == 1
    setup(page, 'Ma en ot.', 'copy'); draw(page, [[0, 60], [200, 90]]); page.evaluate("()=>WR.check()"); page.wait_for_timeout(900)
    assert state(page)['i'] == 1

def test_shaky_childrens_strokes_are_accepted(page):
    ok = tot = 0
    for ch in ['a', 'm', 'k', 'e', 's', 'g', 'b', 'd', 'y', 'r']:
        for lvl in [1, 3]:
            st = setup(page, ch, lvl); random.seed(tot); tot += 1
            for s in st: draw(page, [[x + random.uniform(-6, 6) + (12 if lvl == 3 else 0), y + random.uniform(-6, 6)] for x, y in s[::2]] if len(s) > 2 else s)
            page.wait_for_timeout(200)
            if lvl == 3 and state(page)['i'] == 0: page.evaluate("()=>WR.check()")
            page.wait_for_timeout(900); ok += state(page)['i'] == 1
    assert ok / tot >= 0.9, f'{ok}/{tot}'

def test_a_in_one_go_is_fine_but_scribbles_beyond_are_not(page):
    st = setup(page, 'a', 1)
    draw(page, st[0] + st[1]); page.wait_for_timeout(900)                     # bowl and stem without lifting the finger
    assert state(page)['i'] == 1
    st = setup(page, 'a', 1)
    draw(page, st[0] + [[80, 140], [-10, 150], [90, 20], [0, 120]]); page.wait_for_timeout(300)   # the bowl, then wild scribbling
    s = state(page); assert s['i'] == 0 and s['miss'] >= 1
    assert page.evaluate("()=>cur().st.cur") == 0

def test_clear_starts_the_letter_again_and_nobody_gets_stuck(page):
    st = setup(page, 'a', 1)
    draw(page, st[0]); page.wait_for_timeout(200); assert page.evaluate("()=>cur().st.cur") == 1
    page.evaluate("()=>WR.clear()"); assert page.evaluate("()=>[cur().st.cur, cur().st.done.length]") == [0, 0]
    for _ in range(3): draw(page, [[-5, 140], [60, 140], [60, 10]]); page.wait_for_timeout(1500)
    assert page.evaluate("()=>getComputedStyle(document.querySelector('#exb .wnext')).display") == 'block'   # a way on after 3 misses
    page.click('#exb .wnext'); page.wait_for_timeout(200); assert state(page)['i'] == 1

def test_an_o_is_not_an_a(page):
    import math
    circle = [[25 + 25 * math.cos(math.radians(a)), 75 - 25 * math.sin(math.radians(a))] for a in range(30, 400, 8)]
    for lvl in [1, 2]:
        setup(page, 'a', lvl); draw(page, circle); page.wait_for_timeout(900)
        assert state(page)['i'] == 0 and page.evaluate("()=>cur().st.cur") <= 1      # at most the round part counts, the stem is still missing
    # free writing (level 3): see test_writing_check.py – this check looked 300 ms after drawing, but an accepted letter
    # moves on only after 700 ms, so it passed although the "o" was accepted
