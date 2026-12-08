"""#230: a booklet is shown in pages. On a small phone (360×616, 360×560, 320×568) the title card, two or three lines and
▶ on top of the next line were in the window: a child who did not scroll could finish a booklet without seeing its last
lines. And a long line did not wrap: at 320 px the end of the sentence was outside the window (b11, b26 to b31).
Now a page holds the whole lines that fit above ▶ (measured when it is drawn), ▶ stands at the same place on every page
and turns the page, on the last page it finishes the booklet; ‹ shows the page before; long lines wrap inside their card.
Where everything fits (412×915) there is one page, as before."""
import pytest
from conftest import open_page

SIZES = [(412, 915), (360, 740), (360, 616), (360, 560), (320, 568)]
SMALL = [(360, 616), (360, 560), (320, 568)]
NBOOKS = "() => PATH.filter(u => u.kind === 'BK').length"
FRAME = "await document.fonts.ready; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));"
# start booklet i alone in a session, page at the top
OPEN = """async (i) => { const u = PATH.filter(u => u.kind === 'BK')[i]; ctx = {av: '🦁'}; if (!P()) mkP('en', 'A');
  window.scrollTo(0, 0); startSession(u, [{t: 'book', u}]); """ + FRAME + """ return u.id; }"""
# what the page in view shows: the boxes of title card, ‹, lines and ▶; where the text of each line ends
PAGE = """() => { const B = e => { const r = e.getBoundingClientRect(); return {t: r.top, b: r.bottom, l: r.left, r: r.right}; };
  const end = e => { const g = document.createRange(); g.selectNodeContents(e); return Math.max(...[...g.getClientRects()].map(r => r.right)); };
  const ls = [...document.querySelectorAll('#exb .story button')];
  return {H: innerHeight, W: innerWidth, y: scrollY, sw: document.documentElement.scrollWidth,
    title: document.querySelector('#exb > .card') ? B(document.querySelector('#exb > .card')) : null,
    back: document.querySelector('#exb .bkb') ? B(document.querySelector('#exb .bkb')) : null,
    go: B(document.querySelector('#exb .go')),
    lines: ls.map(l => ({box: B(l), text: l.querySelector('.tt2').textContent, en: l.querySelector('.nt2').textContent,
      ends: [...l.querySelectorAll('.tt2, .nt2')].map(end)}))}; }"""
# every page of booklet i, turned with ▶ (the half second after a turn is skipped); the last ▶ finishes the booklet
WALK = """async (i) => { const pages = [], pg = """ + PAGE + """;
  for (let n = 0; n < 12 && view === 'ses'; n++) { pages.push(pg()); if (cur().st) cur().st.at = 0; document.querySelector('#exb .go').click(); """ + FRAME + """ }
  return {pages, view, want: PATH.filter(u => u.kind === 'BK')[i].ids.map(id => luoOf(I(id)))}; }"""


def walk(pg, i):
    pg.evaluate(OPEN, i)
    return pg.evaluate(WALK, i)


def page_faults(p):
    """what is wrong on one page: a line or ▶ outside the window, a line under ▶, text that ends outside its card"""
    bad, go = [], p['go']
    if p['y'] != 0: bad.append('the page is scrolled')
    if not (0 <= go['t'] and go['b'] <= p['H'] and 0 <= go['l'] and go['r'] <= p['W']): bad.append(('▶ outside the window', go))
    for ln in p['lines']:
        b = ln['box']
        if not (0 <= b['t'] and b['b'] <= p['H']): bad.append((ln['text'], 'outside the window', b))
        if b['b'] > go['t']: bad.append((ln['text'], 'under ▶', b, go))
        if b['l'] < 0 or b['r'] > p['W']: bad.append((ln['text'], 'card wider than the window', b))
        if max(ln['ends']) > b['r'] + .5: bad.append((ln['text'], 'text ends outside its card', ln['ends'], b))
    if p['sw'] > p['W']: bad.append(('the page is wider than the window', p['sw']))
    return bad


@pytest.mark.parametrize('size', SIZES, ids=lambda s: f'{s[0]}x{s[1]}')
def test_every_page_fits_and_shows_every_line_once(browser, app_url, size):
    """For all 32 booklets: on every page every line and ▶ are inside the window without scrolling, no line is under ▶,
       every text ends inside its card; ▶ walks through every line once and in order, the title card only on page one,
       ‹ from page two on, ▶ has the same box on every page, and ▶ on the last page finishes the booklet.
       Before: at 360×616, 360×560 and 320×568 a line under or behind ▶ in all 32; at 320 px the text cut in 7."""
    c, pg = open_page(browser, app_url, viewport={'width': size[0], 'height': size[1]}, has_touch=True, is_mobile=True)
    n, bad, npages = pg.evaluate(NBOOKS), [], []
    assert n == 32, n
    for i in range(n):
        r = walk(pg, i)
        ps, bid = r['pages'], r['want'][0]
        npages.append(len(ps))
        for k, p in enumerate(ps):
            bad += [(i, k, f) for f in page_faults(p)]
            if (p['title'] is None) != (k > 0): bad.append((i, k, 'the title card belongs on page one only'))
            if (p['back'] is None) != (k == 0): bad.append((i, k, '‹ belongs on page two on'))
            if p['go'] != ps[0]['go']: bad.append((i, k, '▶ moved', p['go'], ps[0]['go']))
        if [ln['text'] for p in ps for ln in p['lines']] != r['want']: bad.append((i, 'not every line once and in order', [len(p['lines']) for p in ps]))
        if r['view'] != 'res': bad.append((i, 'the last ▶ did not finish the booklet', r['view']))
    assert pg.errors == [], pg.errors
    c.close()
    assert not bad, bad
    if size == (412, 915): assert set(npages) == {1}, npages          # everything fits: one page, as before
    if size in SMALL: assert min(npages) >= 2, npages                  # the case the issue is about


CSS230 = """() => { for (const s of document.styleSheets) for (let j = s.cssRules.length - 1; j >= 0; j--) {
    const t = s.cssRules[j].selectorText || '';
    if (/bkpg|bkb|\\.story \\.hand|span:last-child/.test(t) || (t === '.story' && s.cssRules[j].style.gridTemplateColumns)) s.deleteRule(j); } }"""
BOXES = """() => [...document.querySelectorAll('#exb > .card, #exb .story button, #exb .go')].map(e => { const r = e.getBoundingClientRect(); return [r.top, r.left, r.width, r.height].map(Math.round); })"""


def test_where_everything_fits_nothing_changes(browser, app_url):
    """412×915: every booklet is one page with the title card, all lines and ▶ where they were before #230 (the same
       page drawn without the rules #230 added to app.css)."""
    c, pg = open_page(browser, app_url, viewport={'width': 412, 'height': 915}, has_touch=True, is_mobile=True)
    bad, now = [], []
    for i in range(pg.evaluate(NBOOKS)):
        pg.evaluate(OPEN, i)
        if pg.evaluate("() => document.getElementById('exb').classList.contains('bkpg') || !!document.querySelector('#exb .bkb')"): bad.append((i, 'paged'))
        now.append(pg.evaluate(BOXES))
    pg.evaluate(CSS230)
    for i in range(pg.evaluate(NBOOKS)):
        pg.evaluate(OPEN, i)
        if pg.evaluate(BOXES) != now[i]: bad.append((i, 'moved', now[i], pg.evaluate(BOXES)))
    assert pg.errors == [], pg.errors
    c.close()
    assert not bad, bad


@pytest.fixture
def phone(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True, is_mobile=True)
    pg.evaluate(OPEN, 0)
    yield pg
    assert pg.errors == [], pg.errors
    c.close()


def first_line(pg):
    return pg.evaluate("() => [cur().st.i, document.querySelector('#exb .story .tt2').textContent]")


def test_a_quick_second_tap_turns_one_page(phone):
    assert phone.evaluate("() => cur().st.k < cur().u.ids.length")
    k = phone.evaluate("() => cur().st.k")
    phone.locator('#exb .go').click(); phone.wait_for_timeout(100); phone.locator('#exb .go').click(); phone.wait_for_timeout(300)
    assert phone.evaluate("() => [view, cur().st.i]") == ['ses', k]
    phone.wait_for_timeout(400)                                          # after half a second ▶ turns again
    phone.locator('#exb .go').click(); phone.wait_for_timeout(200)
    assert phone.evaluate("() => view === 'res' || cur().st.i > " + str(k))


def test_back_shows_the_page_before(phone):
    assert phone.locator('#exb .bkb').count() == 0 and phone.locator('#exb > .card').count() == 1
    one = first_line(phone)
    phone.locator('#exb .go').click(); phone.wait_for_timeout(200)
    assert phone.locator('#exb .bkb').count() == 1 and phone.locator('#exb > .card').count() == 0
    assert first_line(phone) != one
    phone.locator('#exb .bkb').click(); phone.wait_for_timeout(200)
    assert first_line(phone) == one and phone.locator('#exb .bkb').count() == 0 and phone.locator('#exb > .card').count() == 1


def test_a_tap_on_a_line_of_page_two_speaks_it(phone):
    phone.locator('#exb .go').click(); phone.wait_for_timeout(200)
    phone.evaluate("() => { window._said = []; sayLuo = it => { _said.push(it.id); return Promise.resolve(true); }; }")
    want = phone.evaluate("() => cur().u.ids[cur().st.i]")
    phone.locator('#exb .story button').first.click(); phone.wait_for_timeout(100)
    assert phone.evaluate("() => _said") == [want]


def test_a_turned_device_draws_the_page_again_from_the_same_line(phone):
    phone.locator('#exb .go').click(); phone.wait_for_timeout(200)
    two = first_line(phone)
    phone.set_viewport_size({'width': 560, 'height': 360}); phone.wait_for_timeout(500)
    assert first_line(phone) == two
    assert not page_faults(phone.evaluate(PAGE)) or phone.evaluate("() => !document.getElementById('exb').classList.contains('bkpg')")
    phone.set_viewport_size({'width': 360, 'height': 560}); phone.wait_for_timeout(500)
    assert first_line(phone) == two and not page_faults(phone.evaluate(PAGE))


def test_a_very_low_window_scrolls_as_before(browser, app_url):
    """Not even one line fits under the title card: one page with every line, it scrolls and ▶ stays sticky (#211)."""
    c, pg = open_page(browser, app_url, viewport={'width': 360, 'height': 300}, has_touch=True, is_mobile=True)
    pg.evaluate(OPEN, 0)
    assert pg.evaluate("() => [cur().st.k === cur().u.ids.length, document.getElementById('exb').classList.contains('bkpg')]") == [True, False]
    assert pg.evaluate("() => document.querySelectorAll('#exb .story button').length") == pg.evaluate("() => cur().u.ids.length")
    g = pg.evaluate("() => { const r = document.querySelector('#exb .go').getBoundingClientRect(); return [r.bottom <= innerHeight, document.documentElement.scrollHeight > innerHeight]; }")
    assert g == [True, True]
    assert pg.errors == [], pg.errors
    c.close()
