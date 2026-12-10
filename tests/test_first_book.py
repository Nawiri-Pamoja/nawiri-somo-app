"""Issue #162: the first booklet a child passes is its own moment. The result screen shows a big 📖 🎉 above the stars
(visible without reading) and plays the line `ins_book_done` once in the home language (learners of English: only the
Dholuo recording; none → silent). Not passed yet, passed again, a second booklet, lessons and reviews: as before."""
from conftest import open_page, SIGN as SHOWN   # a control's text, an icon as its emoji (#58)
from test_instructions import SPY, REC, KID

# finishes unit `id` with `right` of 10 graded answers, as the lesson runner does at its end
FINISH = """([id, right])=>{const u=PATH.find(x=>x.id===id);
  ses={u, q:[], i:0, right, graded:10, miss:{}, seen:{}, kept:0, fast:0, ins:{}}; finishSession(); return ses.res}"""
SIGN = '.res .bookgoal'


def book_log(page):
    return page.evaluate("()=>LOG.filter(x=>x.startsWith('ins_'))")


def test_first_booklet_shows_the_sign_and_plays_its_line_once(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'ins_book_done|luo')
    assert page.evaluate("()=>PATH.filter(u=>u.kind==='BK')[0].id") == 'B_bk_b01'
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert r['firstBook'] is True and r['stars'] == 3
    assert page.locator(SIGN).count() == 1 and '📖' in page.inner_text(SIGN) and '🎉' in page.inner_text(SIGN)
    assert book_log(page) == ['ins_book_done|luo'] and page.evaluate("()=>LOG.filter(x=>x==='play').length") == 1
    # a re-render does not play it again; a tap stops it (as every instruction)
    page.evaluate("()=>render()"); page.wait_for_timeout(200)
    assert book_log(page) == ['ins_book_done|luo']
    page.click('.res .stars'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[insNow, FAKE[0].paused]") == [None, True]
    # stars, seeds and ▶ as on every result screen
    assert page.locator('.res .stars').count() == 1 and '+15 🌱' in page.inner_text('.res .gain')
    assert page.locator('.row2 .go:not(.alt)').evaluate(SHOWN) == '▶'
    # passing it again: no sign, nothing played
    page.evaluate("()=>{LOG.length=0}")
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert not r['firstBook'] and page.locator(SIGN).count() == 0 and book_log(page) == []


def test_sign_sits_above_the_stars(page):
    page.evaluate(KID, 'en'); page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(100)
    order = page.evaluate("()=>[...document.querySelector('.res').children].map(e=>e.className)")
    assert order.index('bookgoal') < order.index('stars') < order.index('tt'), order
    assert page.evaluate("""()=>document.querySelector('.res .bookgoal').getBoundingClientRect().bottom
      <= document.querySelector('.res .stars').getBoundingClientRect().top + 1""")


def test_without_a_dholuo_recording_nothing_plays(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    page.evaluate(REC, 'ins_book_done|en')                       # an English recording is not the home language
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert r['firstBook'] and page.locator(SIGN).count() == 1     # the sign is there without any sound
    assert book_log(page) == [] and not any(x.startswith('tts:') for x in page.evaluate("()=>LOG")), page.evaluate("()=>LOG")
    assert page.evaluate("()=>insNow") is None


def test_not_passed_yet_then_passed(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'ins_book_done|luo')
    r = page.evaluate(FINISH, ['B_bk_b01', 5]); page.wait_for_timeout(200)       # 1 star: “Tem kendo”, the normal result
    assert r['stars'] == 1 and not r['firstBook'] and page.locator(SIGN).count() == 0 and book_log(page) == []
    assert 'Tem kendo' in page.inner_text('.res')
    r = page.evaluate(FINISH, ['B_bk_b01', 8]); page.wait_for_timeout(200)       # 2 stars: passed now – the moment comes
    assert r['stars'] == 2 and r['firstBook'] and page.locator(SIGN).count() == 1 and book_log(page) == ['ins_book_done|luo']


def test_second_booklet_lessons_reviews_and_learners_of_dholuo_have_no_sign(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'ins_book_done|luo')
    bks = page.evaluate("()=>PATH.filter(u=>u.kind==='BK').map(u=>u.id)")
    page.evaluate(FINISH, ['B_bk_b01', 10])
    page.evaluate("()=>{LOG.length=0}")
    r = page.evaluate(FINISH, [bks[1], 10]); page.wait_for_timeout(200)            # a second booklet
    assert not r['firstBook'] and page.locator(SIGN).count() == 0 and book_log(page) == []
    # a lesson (also a first one) and a review
    page.evaluate(KID, 'en')
    les = page.evaluate("()=>PATH.find(u=>u.stage==='B'&&u.kind!=='BK').id")
    r = page.evaluate(FINISH, [les, 10]); page.wait_for_timeout(100)
    assert not r['firstBook'] and page.locator(SIGN).count() == 0
    page.evaluate("()=>{ses={u:{id:null,en:'Review'},q:[],i:0,right:10,graded:10,miss:{},seen:{},kept:0,fast:0,ins:{}};finishSession()}")
    assert not page.evaluate("()=>ses.res.firstBook") and page.locator(SIGN).count() == 0
    # learners of Dholuo have no booklets on their path; even with every lesson open nothing changes for them
    page.evaluate(KID, 'luo'); page.evaluate("()=>{LOG.length=0}")
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert not r['firstBook'] and page.locator(SIGN).count() == 0 and book_log(page) == []
    assert not any('first little book' in x for x in page.evaluate("()=>LOG"))


def test_sign_and_sun_goal_fit_320px(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    try:
        pg.evaluate(KID, 'en')
        pg.evaluate("()=>{const p=P(); p.last=dayN(); p.today=2; save()}")
        r = pg.evaluate(FINISH, ['B_bk_b01', 10]); pg.wait_for_timeout(1800)     # after the rising animation
        assert r['firstBook'] and r['goal']
        assert pg.locator('.res .bookgoal').count() == 1 and pg.locator('.res .sungoal').count() == 1
        w = pg.evaluate("""()=>[document.documentElement.scrollWidth, ...['.res .bookgoal','.res .sungoal','.res .stars','.row2']
          .map(s=>document.querySelector(s).getBoundingClientRect().right)]""")
        assert all(x <= 320 for x in w), w
        assert pg.errors == [], pg.errors
    finally:
        c.close()
