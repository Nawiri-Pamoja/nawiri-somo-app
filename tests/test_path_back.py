"""Issue #247: back on the path after a lesson. A lesson of the path that was not the child's next lesson (the frontier)
when it was opened (a child repeating an earlier lesson, a helper with "All lessons open") comes back to its own stage
with its node in view: after ✕, the back key, and from the result screen to the path. The next lesson comes back as
before (the frontier; after finishing the last lesson of a stage that is the new stage). The review 🔁, dialogues from
"Play" and the bottom bar's path tab are unchanged."""
import pytest
from conftest import open_page

SIZES = [(360, 740), (320, 568)]
INVIEW = """s=>{const e=document.querySelector(s); if(!e) return false; const r=e.getBoundingClientRect(), h=Math.max(0, document.querySelector('header').getBoundingClientRect().bottom),
  nav=document.getElementById('nav').getBoundingClientRect().top; return r.top>=h-1&&r.bottom<=nav+1}"""     # inside the window, above the bottom bar
ON = "document.querySelector('.stages .on').dataset.st"


def make(page, upto='C'):
    """a learner of English from stage A whose next lesson is the first of `upto`"""
    page.evaluate("""s=>{S.set.openAll=false;S.set.sw=false;ctx={av:'🦁',name:'Ann'};mkP('en','A');
      const p=P(), f=firstIdx(s); PATH.filter(u=>u.idx<f).forEach(u=>p.stars[u.id]=3); save(); go('home')}""", upto)
    assert page.evaluate("PATH[frontier(P())].id") == page.evaluate("s=>PATH[firstIdx(s)].id", upto)


def far(page, st):
    """a lesson far down in stage st (not a dialogue or story: they have their own screen first)"""
    return page.evaluate("s=>PATH.filter(u=>u.stage===s&&!['D','ST'].includes(u.kind)).slice(-2)[0].id", st)


def open_from_path(page, uid):
    st = page.evaluate("i=>PATH.find(u=>u.id===i).stage", uid)
    page.evaluate("s=>go('home',{stage:s})", st)
    page.click(f"""#app .path button[onclick="openUnit('{uid}')"]""")
    page.wait_for_timeout(150)
    assert page.evaluate("view") == 'ses' and page.evaluate("ses.u.id") == uid


def at_lesson(page, st, uid):
    page.wait_for_timeout(300)
    assert page.evaluate("view") == 'home'
    assert page.evaluate(ON) == st
    assert page.evaluate("document.getElementById('atnode').getAttribute('onclick')") == f"openUnit('{uid}')"
    assert page.evaluate(INVIEW, '#atnode'), (st, uid)


def at_frontier(page):
    page.wait_for_timeout(300)
    assert page.evaluate("view") == 'home'
    assert page.evaluate(ON) == page.evaluate("PATH[frontier(P())].stage")
    assert page.evaluate("ctx.stage") is None and page.locator('#atnode').count() == 0


@pytest.mark.parametrize('w,h', SIZES)
def test_an_earlier_lesson_comes_back_to_its_stage(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        a = far(page, 'A')
        # ✕
        open_from_path(page, a)
        page.click('.sxtop .x')
        at_lesson(page, 'A', a)
        # the back key in the lesson
        open_from_path(page, a)
        page.go_back()
        at_lesson(page, 'A', a)
        # finished: the result screen's way to the path (▶ there opens the next lesson of A, as in every exercise)
        open_from_path(page, a)
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        assert page.evaluate("view") == 'res'
        page.click('.topath')
        at_lesson(page, 'A', a)
        # finished, then the back key on the result screen
        open_from_path(page, a)
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.go_back()
        at_lesson(page, 'A', a)
        # the bottom bar's path tab: the frontier, as before
        page.click('#nav button:first-child')
        at_frontier(page)
        assert page.evaluate(ON) == 'C'
        # a redraw (another copy saved, the app's second draw) does not move the page again
        open_from_path(page, a)
        page.click('.sxtop .x'); page.wait_for_timeout(300)
        page.evaluate("scrollTo(0,0)"); page.evaluate("render()"); page.wait_for_timeout(200)
        assert page.evaluate("scrollY") == 0
        assert page.errors == [], page.errors
    finally:
        c.close()


@pytest.mark.parametrize('w,h', SIZES)
def test_the_next_lesson_comes_back_as_before(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        fr = page.evaluate("PATH[frontier(P())].id")
        page.click('#nownode'); page.wait_for_timeout(150)
        assert page.evaluate("ses.u.id") == fr
        page.click('.sxtop .x')
        at_frontier(page)
        assert page.evaluate(INVIEW, '#nownode')
        # finished: the path shows the new next lesson
        page.click('#nownode'); page.wait_for_timeout(150)
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.click('.topath')
        at_frontier(page)
        assert page.evaluate("PATH[frontier(P())].idx") == page.evaluate("firstIdx('C')") + 1
        # the last lesson of a stage as the next lesson: the new stage is shown
        make(page, 'D')
        last = page.evaluate("PATH[firstIdx('D')-1]")
        page.evaluate("()=>{const p=P();delete p.stars[PATH[firstIdx('D')-1].id];save();go('home')}")
        assert page.evaluate("PATH[frontier(P())].id") == last['id'] and page.evaluate(ON) == 'C'
        page.click('#nownode'); page.wait_for_timeout(150)
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.click('.topath')
        at_frontier(page)
        assert page.evaluate(ON) == 'D'
        assert page.errors == [], page.errors
    finally:
        c.close()


@pytest.mark.parametrize('w,h', [(360, 740), (360, 560)])
def test_a_lesson_that_opens_the_next_stage_shows_the_new_stage(browser, app_url, w, h):
    """Found by the review of #247: the last lesson of a stage that was not the frontier when it started (from stage C
       on the lesson after the frontier is open too), and ↻ on the result screen that opened the stage."""
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        # the last lesson of C is finished while the one before it is still open
        make(page, 'D')
        last = page.evaluate("PATH[firstIdx('D')-1]")
        page.evaluate("()=>{const p=P(),f=firstIdx('D');delete p.stars[PATH[f-1].id];delete p.stars[PATH[f-2].id];save();go('home')}")
        assert page.evaluate("PATH[frontier(P())].idx") == last['idx'] - 1 and page.evaluate(ON) == 'C'
        assert page.evaluate("i=>unlocked(P(),PATH[i])", last['idx'])
        open_from_path(page, last['id'])
        assert page.evaluate("ses.back.stage") == 'C'                  # not the next lesson when it starts
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        assert page.evaluate("PATH[frontier(P())].idx") == last['idx'] + 1
        page.click('.topath')
        at_frontier(page)
        assert page.evaluate(ON) == 'D'
        # the same finish, then the back key on the result screen
        page.evaluate("()=>{const p=P(),f=firstIdx('D');delete p.stars[PATH[f-1].id];save();go('home')}")
        open_from_path(page, last['id'])
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.go_back()
        at_frontier(page)
        assert page.evaluate(ON) == 'D'
        # the last lesson of C as the next lesson, ↻ on its result screen, then ✕ in the repeated lesson
        make(page, 'D')
        page.evaluate("()=>{const p=P();delete p.stars[PATH[firstIdx('D')-1].id];save();go('home')}")
        page.click('#nownode'); page.wait_for_timeout(150)
        assert page.evaluate("ses.u.id") == last['id']
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.click('.rbtn .go.alt'); page.wait_for_timeout(150)
        assert page.evaluate("[view, ses.u.id]") == ['ses', last['id']]
        page.click('.sxtop .x')
        at_frontier(page)
        assert page.evaluate(ON) == 'D'
        # ↻ twice, finished again, the pill
        page.evaluate("()=>{const p=P();delete p.stars[PATH[firstIdx('D')-1].id];save();go('home')}")
        page.click('#nownode'); page.wait_for_timeout(150)
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        for _ in range(2):
            page.click('.rbtn .go.alt'); page.wait_for_timeout(150)
            page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.click('.topath')
        at_frontier(page)
        assert page.evaluate(ON) == 'D'
        # opened from the path again later, it is an earlier lesson like any other: its own stage
        open_from_path(page, last['id'])
        page.click('.sxtop .x')
        at_lesson(page, 'C', last['id'])
        open_from_path(page, last['id'])
        page.evaluate("finishSession()"); page.wait_for_timeout(100)
        page.click('.topath')
        at_lesson(page, 'C', last['id'])
        assert page.errors == [], page.errors
    finally:
        c.close()


@pytest.mark.parametrize('w,h', SIZES)
def test_all_lessons_open_a_lesson_of_stage_g(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        page.evaluate("()=>{S.set.openAll=true}")
        g = far(page, 'G')
        open_from_path(page, g)
        page.click('.sxtop .x')
        at_lesson(page, 'G', g)
        page.click('#nav button:first-child')
        at_frontier(page)
        assert page.evaluate(ON) == 'C'
        assert page.errors == [], page.errors
    finally:
        c.close()


def test_the_last_lesson_of_the_path_comes_back_with_play(page):
    """▶ on the result screen goes to the path where there is no next lesson to open"""
    make(page)
    page.evaluate("()=>{S.set.openAll=true}")
    last = page.evaluate("PATH[PATH.length-1]")
    if last['kind'] in ('D', 'ST'):
        pytest.skip('the last lesson is a dialogue or story')
    open_from_path(page, last['id'])
    page.evaluate("finishSession()"); page.wait_for_timeout(100)
    page.click('.rbtn .go:not(.alt)')
    at_lesson(page, last['stage'], last['id'])


def test_dialogue_from_the_path_and_from_play(page):
    make(page)
    page.evaluate("()=>{S.set.openAll=true}")
    d = page.evaluate("PATH.filter(u=>u.kind==='D').slice(-1)[0]")
    # from the path: its ✕ before the questions, and ✕ in its questions
    page.evaluate("s=>go('home',{stage:s})", d['stage'])
    page.click(f"""#app .path button[onclick="openUnit('{d['id']}')"]"""); page.wait_for_timeout(150)
    assert page.evaluate("view") == 'dlg'
    page.click('.xtop')
    at_lesson(page, d['stage'], d['id'])
    page.evaluate("i=>openUnit(i)", d['id'])
    page.evaluate("()=>startSession(ctx.u,sessionFor(ctx.u),!ctx.k)"); page.wait_for_timeout(100)
    page.click('.sxtop .x')
    at_lesson(page, d['stage'], d['id'])
    # from Play's list: back to the list, and its questions back to the path as before
    page.evaluate("i=>openUnit(i,'D')", d['id'])
    page.click('.xtop'); page.wait_for_timeout(100)
    assert page.evaluate("[view, ctx.k]") == ['list', 'D']
    page.evaluate("i=>openUnit(i,'D')", d['id'])
    page.evaluate("()=>startSession(ctx.u,sessionFor(ctx.u),!ctx.k)"); page.wait_for_timeout(100)
    page.click('.sxtop .x')
    at_frontier(page)


def test_review_comes_back_as_before(page):
    make(page)
    page.evaluate("()=>{const p=P();Object.keys(ITEMS).filter(i=>ITEMS[i].kind==='w').slice(0,12).forEach(i=>p.prog[i]={b:1,d:0});save()}")
    page.evaluate("startReview()"); page.wait_for_timeout(100)
    assert page.evaluate("view") == 'ses'
    page.click('.sxtop .x')
    at_frontier(page)
    page.evaluate("startReview()"); page.wait_for_timeout(100)
    page.evaluate("finishSession()"); page.wait_for_timeout(100)
    page.click('.rbtn .go:not(.alt)')
    at_frontier(page)
