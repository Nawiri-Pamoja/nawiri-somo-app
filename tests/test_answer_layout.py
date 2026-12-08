"""#31: after a tap on a choice nothing on the screen moves. The feedback line and ▶ keep their place from the start,
   so a quick second tap at the same spot still hits the same card (seen on a 360×740 screen in stage A).
   #211: on a low window (360×616 installed on a small phone, 360×560 a browser tab, 320×568) that place was below the
   window: after a wrong tap on four pictures, a first sound or an English word the child saw no ▶ (only a swipe up
   showed it). Now it is inside the window from the start; where it cannot fit, a wrong tap brings it into view. The
   booklet page keeps ▶ at the lower edge of the window while its lines scroll under it."""
import pytest
from conftest import open_page

# each exercise alone in a session; `bad(right)` = the index of a wrong (or the right) choice
EXS = {
    'pick hear': """{ex: pk(I('ani_dog'), 'a>p', null, 2), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'pick read': """{ex: Object.assign(pk(I('ani_dog'), 't>p'), {silent: true}), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",   # an English word, 4 pictures
    'pick hear 4': """{ex: pk(I('ani_dog'), 'a>p', null, 4), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    # the highest four-picture task: plurals are two pictures in one card (they took two lines at 360 px)
    'pick hear 4 plurals': """{ex: Object.assign(pk(I('ani_dog'), 'a>p', null, 4), {st: {a: 'a', b: 'p', sel: -1, opts: ['pl_cows', 'pl_goats', 'ani_dog', 'pl_birds'].map(I)}}), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'pick read Dholuo 3': """{ex: Object.assign(pk(I('ani_dog'), 'n>p', null, 3, 1), {silent: true}), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    # hear a syllable (faked recordings as in test_letter_syllables.py: the big 🔊 as in a letter lesson)
    'pick syllable': """{ex: (KIND.syl.forEach(s => haveLocal.add(s.id + '|luo')), Object.assign(pk(sylItem('ma'), 'la>n', ['ma', 'mo', 'ta', 'to'].map(sylItem), 4), {only: true})), bad: r => cur().st.opts.findIndex(o => (o === cur().it) === r)}""",
    'pick letter': """{ex: pk(I('abc_b'), 'a>l', KIND.abc), bad: r => cur().st.opts.findIndex(o => (o.id === 'abc_b') === r)}""",
    'pick picture word': """{ex: pk(I('ani_dog'), 'p>t'), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'pick Dholuo word': """{ex: pk(I('ani_dog'), 'n>t'), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}""",
    'first sound': """{ex: firstSound('m', 1)[0], bad: r => cur().opts.findIndex(o => (o.id === cur().ans) === r)}""",
    'first sound ng\'': """{ex: firstSound("ng'", 1)[0], bad: r => cur().opts.findIndex(o => (o.id === cur().ans) === r)}""",
    'capital': """{ex: sessionFor(PATH.find(u => u.kind === 'CAP')).find(e => e.kind === 'cap'), bad: r => cur().opts.findIndex(o => (o.v === cur().ans) === r)}""",
    'name': """{ex: sessionFor(PATH.find(u => u.kind === 'CAP')).find(e => e.kind === 'name'), bad: r => cur().opts.findIndex(o => (o.v === cur().ans) === r)}""",
    'count': """{ex: Object.assign(sessionFor(PATH.filter(u => u.kind === 'NUM').pop()).find(e => e.kind === 'count'), {num: 9, prompt: '<div class="cnt">' + emo('🐐').repeat(9) + '</div>'}), bad: r => cur().opts.findIndex(o => (o.v === cur().ans) === r)}""",
    'true/false': """{ex: {t: 'tf', text: 'dog', pic: '🐕', truth: true, lang: 'en', sayIt: I('ani_dog')}, bad: r => r ? 0 : 1}""",
    'story question': """{ex: {t: 'q', q: 'Who?', a: 'Ama', opts: ['Ama', 'Juma', 'Oti'], sayIt: I('ani_dog')}, bad: r => cur().st.opts.findIndex(o => (o === 'Ama') === r)}""",
}
BOXES = """() => [...document.querySelectorAll('#exb .card, #exb .opt')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })"""

@pytest.mark.parametrize('right', [False, True], ids=['wrong', 'right'])
@pytest.mark.parametrize('name', list(EXS))
def test_a_tap_moves_nothing(page, name, right):
    page.set_viewport_size({'width': 360, 'height': 740})
    page.evaluate("(s) => { ctx = {av: '🦁'}; mkP('en', 'A'); const e = (0, eval)('(' + s + ')'); window._bad = e.bad; startSession(PATH[0], [e.ex]); }", EXS[name])
    assert page.evaluate("() => !!ses")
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


# ================= #211: a low window =================
SMALL = [(360, 616), (360, 560), (320, 568)]
START = "(s) => { ctx = {av: '🦁'}; if (!P()) mkP('en', 'A'); const e = (0, eval)('(' + s + ')'); window._bad = e.bad; ses = null; startSession(PATH[0], [e.ex]); window.scrollTo(0, 0); if (!ses) throw new Error(\"no session\"); }"
READY = "() => [...document.querySelectorAll('#exb img')].every(i => i.complete) && document.fonts.status === 'loaded'"
GO = """() => { const b = document.querySelector('#exb .go'), r = b.getBoundingClientRect();
  return {t: r.top, b: r.bottom, H: innerHeight, y: scrollY, shown: b.tagName === 'BUTTON' && !b.classList.contains('ghost')}; }"""

@pytest.fixture(params=SMALL, ids=lambda s: f'{s[0]}x{s[1]}')
def small(browser, app_url, request):
    c, pg = open_page(browser, app_url, viewport={'width': request.param[0], 'height': request.param[1]}, has_touch=True, is_mobile=True)   # a phone: no scrollbar
    pg.size = request.param
    yield pg
    assert pg.errors == [], pg.errors
    c.close()

def opened(pg, ex):
    pg.evaluate(START, ex); pg.wait_for_function(READY)

@pytest.mark.parametrize('right', [False, True], ids=['wrong', 'right'])
def test_next_is_inside_a_low_window_without_scrolling(small, right):
    """Before: below the window after a wrong tap on four pictures, a first sound and an English word with four pictures."""
    bad = []
    for name, ex in EXS.items():
        opened(small, ex)
        g = small.evaluate(GO)
        if not (0 <= g['t'] and g['b'] <= g['H']): bad.append((name, 'the place of ▶ is outside the window', g)); continue
        before = small.evaluate(BOXES)
        small.locator('#exb .opt').nth(small.evaluate("(r) => _bad(r)", right)).click(); small.wait_for_timeout(200)
        g = small.evaluate(GO)
        if small.evaluate("() => view") != 'ses' or small.locator('#exb .opt.bad').count() != (0 if right else 1): bad.append((name, 'the answer')); continue
        if g['shown'] == right: bad.append((name, '▶ only after a wrong tap', g))
        if not (0 <= g['t'] and g['b'] <= g['H'] and g['y'] == 0): bad.append((name, '▶ is not inside the window without scrolling', g))
        if small.evaluate(BOXES) != before: bad.append((name, 'a card moved'))
    assert not bad, bad

def test_where_it_cannot_fit_a_wrong_tap_brings_next_into_view(small):
    """An English sentence → Dholuo (stage C on: a picture, the sentence, 🔊 and four lines of text) does not fit at 560 px:
       there a wrong tap scrolls ▶ into view; the cards keep their place on the page."""
    ex = """{ex: pk(I('ani_dog'), 't>n'), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}"""
    opened(small, ex)
    page_boxes = "() => [...document.querySelectorAll('#exb .card, #exb .opt')].map(b => Math.round(b.getBoundingClientRect().top + scrollY))"
    before = small.evaluate(page_boxes)
    small.locator('#exb .opt').nth(small.evaluate("() => _bad(false)")).click()
    small.wait_for_function("() => { const b = document.querySelector('#exb button.go'); return b && b.getBoundingClientRect().bottom <= innerHeight && b.getBoundingClientRect().top >= 0; }", timeout=5000)
    assert small.evaluate(page_boxes) == before

def test_the_next_task_opens_at_the_top(small):
    """After ▶ had to be scrolled into view, the next task opens at the top of the page again: its ✕, the progress bar and
       the first line of the question are in the window (before: the page stayed scrolled, the question was cut off)."""
    small.evaluate("() => { ctx = {av: '🦁'}; if (!P()) mkP('en', 'A'); ses = null; startSession(PATH[0], [pk(I('ani_dog'), 't>n'), pk(I('ani_dog'), 't>n')]); window.scrollTo(0, 0); }")
    small.wait_for_function(READY)
    small.locator('#exb .opt').nth(small.evaluate("() => cur().st.opts.findIndex(o => o.id !== 'ani_dog')")).click()
    small.wait_for_function("() => { const b = document.querySelector('#exb button.go'); return b && b.getBoundingClientRect().bottom <= innerHeight; }", timeout=5000)
    small.wait_for_timeout(700)                                                        # the smooth scroll has ended
    scrolled = small.evaluate("() => scrollY")
    if small.size[1] <= 568: assert scrolled > 0, small.size                          # this is the case the test is about
    small.locator('#exb button.go').click(); small.wait_for_timeout(300)
    assert small.evaluate("() => ses.i") == 1
    assert small.evaluate("() => [scrollY, document.querySelector('.sxtop .x').getBoundingClientRect().top >= 0]") == [0, True]

def test_a_right_tap_scrolls_nothing(small):
    ex = """{ex: pk(I('ani_dog'), 't>n'), bad: r => cur().st.opts.findIndex(o => (o.id === 'ani_dog') === r)}"""
    opened(small, ex)
    small.locator('#exb .opt').nth(small.evaluate("() => _bad(true)")).click(); small.wait_for_timeout(600)
    assert small.evaluate("() => scrollY") == 0

# ----- the booklet page: ▶ stays at the lower edge while the lines scroll under it -----
BOOK = """async (i) => { const u = PATH.filter(u => u.kind === 'BK')[i]; ctx = {av: '🦁'}; if (!P()) mkP('en', 'A');
  startSession(u, [{t: 'book', u}]); window.scrollTo(0, 0); await document.fonts.ready; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const R = e => { const r = e.getBoundingClientRect(); return {t: r.top, b: r.bottom}; }, go = () => R(document.querySelector('#exb .go')), lines = [...document.querySelectorAll('#exb .story button')];
  const top = go(); window.scrollTo(0, document.documentElement.scrollHeight); await new Promise(r => requestAnimationFrame(r));
  const end = {go: go(), last: R(lines[lines.length - 1])}; window.scrollTo(0, 0);
  return {id: u.id, H: innerHeight, top, end, fits: document.documentElement.scrollHeight <= innerHeight}; }"""
NBOOKS = "() => PATH.filter(u => u.kind === 'BK').length"

def book_check(pg):
    bad, n = [], pg.evaluate(NBOOKS)
    assert n == 32, n
    for i in range(n):
        r = pg.evaluate(BOOK, i)
        if not (0 <= r['top']['t'] and r['top']['b'] <= r['H']): bad.append((r['id'], '▶ is not inside the window', r['top']))
        if not (r['end']['last']['b'] <= r['end']['go']['t'] and r['end']['go']['b'] <= r['H']): bad.append((r['id'], 'at the end the last line is under ▶', r['end']))
    return bad

def test_booklet_next_is_inside_a_low_window(small):   # before: below the window for all 32 booklets
    bad = book_check(small)
    assert not bad, bad

@pytest.mark.parametrize('size', [(360, 740), (412, 860)], ids=['360x740', '412x860'])
def test_booklet_next_on_a_high_window(browser, app_url, size):
    """360×740: before, ▶ was below the window for 5 booklets. Where the page fits, ▶ keeps its place under the lines."""
    c, pg = open_page(browser, app_url, viewport={'width': size[0], 'height': size[1]}, has_touch=True, is_mobile=True)
    bad = book_check(pg)
    for i in range(pg.evaluate(NBOOKS)):
        r = pg.evaluate(BOOK, i)
        if r['fits'] and pg.evaluate("""() => { const b = document.querySelector('#exb .go'), t = b.getBoundingClientRect().top; b.style.position = 'static';
            const s = b.getBoundingClientRect().top; b.style.position = ''; return Math.abs(t - s) > .5; }"""): bad.append((r['id'], '▶ left its place although the page fits'))
    assert pg.errors == [], pg.errors
    c.close()
    assert not bad, bad
