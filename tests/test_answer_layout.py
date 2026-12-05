"""#31: after a tap on a choice nothing on the screen moves. The feedback line and ▶ keep their place from the start,
   so a quick second tap at the same spot still hits the same card (seen on a 360×740 screen in stage A)."""
import pytest

# each exercise alone in a session; `bad(right)` = the index of a wrong (or the right) choice
EXS = {
    'pick hear': """{ex: pk(I('ani_dog'), 'a>p', null, 2), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'pick read': """{ex: Object.assign(pk(I('ani_dog'), 't>p'), {silent: true}), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'first sound': """{ex: firstSound('m', 1)[0], bad: r => cur().opts.findIndex(o => (o.id === cur().ans) === r)}""",
    'true/false': """{ex: {t: 'tf', text: 'dog', pic: '🐕', truth: true, lang: 'en', sayIt: I('ani_dog')}, bad: r => r ? 0 : 1}""",
    'story question': """{ex: {t: 'q', q: 'Who?', a: 'Ama', opts: ['Ama', 'Juma', 'Oti'], sayIt: I('ani_dog')}, bad: r => cur().st.opts.findIndex(o => (o === 'Ama') === r)}""",
}
BOXES = """() => [...document.querySelectorAll('#exb .card, #exb .opt')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })"""

@pytest.mark.parametrize('right', [False, True], ids=['wrong', 'right'])
@pytest.mark.parametrize('name', list(EXS))
def test_a_tap_moves_nothing(page, name, right):
    page.set_viewport_size({'width': 360, 'height': 740})
    page.evaluate("(s) => { ctx = {av: '🦁'}; mkP('en', 'A'); const e = (0, eval)('(' + s + ')'); window._bad = e.bad; startSession(PATH[0], [e.ex]); }", EXS[name])
    page.wait_for_timeout(200)
    assert page.locator('#exb button.go').count() == 0 and not page.locator('#exb .fb').is_visible()   # nothing to see before the tap
    before = page.evaluate(BOXES)
    page.locator('#exb .opt').nth(page.evaluate("(r) => _bad(r)", right)).click(); page.wait_for_timeout(200)
    assert page.evaluate("() => view") == 'ses' and page.locator('#exb .opt.bad').count() == (0 if right else 1)
    assert page.locator('#exb button.go').count() == (0 if right else 1)                           # ▶ only after a wrong tap
    if not right: assert page.locator('#exb button.go').is_visible()
    assert page.evaluate(BOXES) == before                                                           # the cards did not move


def test_a_scrollbar_never_shifts_the_cards(page):
    """Seen in CI (5 Dec): after a right tap the page grew a few px past 740, a classic scrollbar appeared and every card
    moved 7 px to the left. The space for the scrollbar is always kept free (Android draws scrollbars over the page)."""
    assert page.evaluate("() => getComputedStyle(document.documentElement).scrollbarGutter") == 'stable'
