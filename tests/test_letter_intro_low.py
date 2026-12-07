"""#195: the letter introduction on a low window (lower than 700 px: small phones, a browser tab, a tablet held sideways).

Before, the board got 30 % of the window height: the letter to trace was 7–8 mm high, a stroke 3 mm beside the line was
not counted, and ▶ was below the window. Now the board stands on the left, as tall as the window allows, and the key
word and the syllables on the right; a digraph on a narrow window keeps the board above with 44 % of the height, and
the finished tracing brings ▶ into view. From 700 px on nothing changes.
1 mm = 6.3 CSS px (Android: 160 px per inch). All inputs are fixed (no random numbers)."""
import pytest
from conftest import open_page
from test_writing_check import fine

LOW = [(360, 560), (360, 640), (320, 568), (1024, 552)]
HIGH = [(360, 740), (412, 860)]
SINGLE = list('amotikunleprbdgwysjhf')
DIGRAPHS = ['ch', 'ny', 'dh', 'th', "ng'", 'ng']
PX_MM = 6.3

PROBE = r"""
window.__liRect = e => { const r = e.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
window.__liOpen = async (l, quick) => {
  ctx = {av: '🦁', name: 'T'}; if (!P()) mkP('en', 'A'); helper = !!quick; QUICK = !!quick;
  const ex = l.startsWith('abc_') ? {t: 'eintro', it: I(l)} : {t: 'lintro', l, u: PATH.find(u => u.kind === 'LT' && u.l === l)};
  startSession({id: null}, [ex, {t: 'meet', it: I('ani_dog')}]); window.scrollTo(0, 0); await wait(20);
  return [...document.querySelectorAll('#exb .wcv')].pop();
};
window.__liInfo = async (l, quick) => {
  const cv = await __liOpen(l, quick), q = s => document.querySelector('#exb ' + s), kw = q('.keyw'), pen = q('.pen'), sc = cv._map(1, 0)[0] - cv._map(0, 0)[0];
  return {l, sc, mm: 50 * sc / 6.3, lw: hwLayout(l.replace('abc_', '')).w + 32, cv: __liRect(cv), css: [parseFloat(cv.style.width), parseFloat(cv.style.height)],
    card: __liRect(q('.card')), go: __liRect(q('.go')), kw: __liRect(kw), word: __liRect(kw.querySelector('.hand')), text: kw.querySelector('.hand').textContent, font: parseFloat(getComputedStyle(kw.querySelector('.hand')).fontSize), side: q('.card').classList.contains('lside'),
    kwFit: kw.scrollWidth <= kw.clientWidth && kw.scrollHeight <= kw.clientHeight, pen: pen && __liRect(pen),
    btn: [...document.querySelectorAll('#exb button')].map(__liRect), W: window.innerWidth, H: window.innerHeight, docW: document.documentElement.scrollWidth, strokes: cv._strokes};
};
window.__liDraw = (cv, pts) => { const r = cv.getBoundingClientRect();
  const ev = (type, p) => { const [x, y] = cv._map(p[0], p[1]);
    cv.dispatchEvent(new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 1, bubbles: true, cancelable: true, isPrimary: true, pointerType: 'touch'})); };
  ev('pointerdown', pts[0]); for (const p of pts.slice(1)) ev('pointermove', p); ev('pointerup', pts[pts.length - 1]); };
// trace the letter of the introduction with these strokes (one pen-down each); the state of the board afterwards
window.__liTrace = async (l, strokes) => { const cv = await __liOpen(l);
  for (const s of strokes) { __liDraw(cv, s); if (cur().wst.st.ok) break; }
  const st = cur().wst.st; return {ok: st.ok, miss: st.miss, cur: st.cur}; };
true
"""

def opened(browser, app_url, size):
    c, pg = open_page(browser, app_url, viewport={'width': size[0], 'height': size[1]}, has_touch=True, is_mobile=True)   # a phone: no scrollbar beside the page
    pg.evaluate(PROBE)
    return c, pg

@pytest.fixture(params=LOW, ids=lambda s: f'{s[0]}x{s[1]}')
def low(browser, app_url, request):
    c, pg = opened(browser, app_url, request.param); pg.size = request.param
    yield pg
    assert pg.errors == [], pg.errors
    c.close()

@pytest.fixture(params=[s for s in LOW if s[0] < 700], ids=lambda s: f'{s[0]}x{s[1]}')   # narrow: a digraph keeps the board above
def phone(browser, app_url, request):
    c, pg = opened(browser, app_url, request.param); pg.size = request.param
    yield pg
    assert pg.errors == [], pg.errors
    c.close()

@pytest.fixture(params=HIGH, ids=lambda s: f'{s[0]}x{s[1]}')
def high(browser, app_url, request):
    c, pg = opened(browser, app_url, request.param); pg.size = request.param
    yield pg
    assert pg.errors == [], pg.errors
    c.close()

def info(pg, l, quick=False): return pg.evaluate("([l, q]) => __liInfo(l, q)", [l, quick])
def inside(r, i, eps=.5): return r['l'] >= -eps and r['t'] >= -eps and r['r'] <= i['W'] + eps and r['b'] <= i['H'] + eps
def within(r, o, eps=.5): return r['l'] >= o['l'] - eps and r['t'] >= o['t'] - eps and r['r'] <= o['r'] + eps and r['b'] <= o['b'] + eps
def apart(a, b): return a['r'] <= b['l'] or b['r'] <= a['l'] or a['b'] <= b['t'] or b['b'] <= a['t']
def moved(s, dx): return [[x + dx, y] for x, y in s]

# ================= the letter is big enough =================
def test_the_letter_to_trace_is_big_enough(low):   # before: 7.2–8.4 mm
    need = 9 if low.size == (320, 568) else 11
    small = [(l, round(i['mm'], 1)) for l in SINGLE for i in [info(low, l)] if i['mm'] < need]
    small += [(l, round(i['mm'], 1)) for l in DIGRAPHS for i in [info(low, l)] if i['mm'] < 10]
    assert not small, small

def test_a_stroke_3_mm_beside_the_line_counts(low):   # before: not accepted for 16–20 of the 21 letters (coverage)
    bad = []
    for l in SINGLE:
        i = info(low, l); mm = PX_MM / i['sc']
        r = low.evaluate("([l, s]) => __liTrace(l, s)", [l, fine([moved(s, 3 * mm) for s in i['strokes']])])
        if not r['ok'] or r['miss']: bad.append((l, r))
    assert not bad, (len(bad), bad)

# ================= ▶ is reachable, nothing is cut off =================
def test_next_is_inside_the_window(low):   # before: outside in 19 of 27 lessons at 360×560, in 22 at 320×568
    letters = SINGLE + (DIGRAPHS if low.size[0] >= 700 else [])
    out = [(l, round(i['go']['b']), i['H']) for l in letters for i in [info(low, l)] if not inside(i['go'], i)]
    assert not out, out

def test_a_finished_digraph_brings_next_into_view(phone):   # on a wide window ▶ is inside from the start (test above)
    low = phone
    for l in DIGRAPHS:
        i = info(low, l)
        assert i['go']['b'] > i['H'], (l, i['go'])                       # the board above, 44 % of the height: the page is higher than the window
        r = low.evaluate("([l, s]) => __liTrace(l, s)", [l, fine(i['strokes'])])
        assert r['ok'] and not r['miss'], (l, r)
        # ▶ pulses and ends 16 px above the lower edge of the window (the pulse grows it by up to 2 px); waits for the scrolling to end
        low.wait_for_function("""() => { const b = document.querySelector('#exb .go'), r = b.getBoundingClientRect();
          return b.classList.contains('pulse') && r.top >= 0 && r.bottom <= innerHeight - 13 && cur().t === 'lintro'; }""", timeout=5000)

def test_nothing_is_cut_off(low):
    bad = []
    for l in SINGLE + DIGRAPHS:
        i = info(low, l)
        if i['docW'] > i['W'] or i['card']['l'] < 0 or i['card']['r'] > i['W']: bad.append((l, 'the card is wider than the window', i['card']))
        if not within(i['cv'], i['card']): bad.append((l, 'the board leaves the card', i['cv']))
        if abs(i['cv']['w'] - i['css'][0]) > .5 or abs(i['cv']['h'] - i['css'][1]) > .5: bad.append((l, 'the board is squeezed', i['cv'], i['css']))
        if not (i['kwFit'] and within(i['word'], i['kw']) and within(i['kw'], i['card']) and i['word']['h'] < 1.7 * i['font']): bad.append((l, 'the key word', i['text'], i['kw'], i['word']))
        if min(min(b['w'], b['h']) for b in i['btn']) < 56 - .5: bad.append((l, 'a button is smaller than 56 px', i['btn']))
        if not all(within(b, i['card']) for b in i['btn'][:-1]): bad.append((l, 'a button leaves the card'))
    assert not bad, bad

def test_the_longest_key_words_are_among_them(low):   # the words the layout was measured with
    words = {l: info(low, l)['text'] for l in SINGLE + DIGRAPHS}
    assert {'sulwe', "wang'", 'atudo', 'ofuko', "dhiang'", "ang'wen"} <= set(words.values()), words

def test_the_board_stands_beside_the_buttons_for_single_letters(low):
    for l in SINGLE:
        i = info(low, l)
        assert i['cv']['r'] <= i['kw']['l'] and min(b['l'] for b in i['btn'][:-1]) >= i['cv']['r'], (l, i['cv'], i['kw'])

def test_quick_edit_pen_does_not_cover_the_key_word(low):
    bad = []
    for l in SINGLE + DIGRAPHS:
        i = info(low, l, True)
        assert i['pen'], l
        # beside the buttons the ✎ stands in their column; with the board above it keeps its corner of the card, as on high windows
        if not (apart(i['pen'], i['kw']) and within(i['pen'], i['card']) and (apart(i['pen'], i['cv']) or not i['side'])): bad.append((l, i['pen'], i['kw'], i['cv']))
    info(low, 'a')                                                       # quick edit off again
    assert not bad, bad

# ================= English letters =================
def test_english_letter_introduction(low):
    i = info(low, 'abc_a')
    need = 10 if low.size == (360, 560) else 9                            # before: 7.3 mm at 360×560; at 320 px half of the width limits the board
    assert i['mm'] >= need and inside(i['go'], i), (i['mm'], i['go'])
    assert i['docW'] <= i['W'] and within(i['cv'], i['card']), (i['cv'], i['card'])

# ================= windows of 700 px and higher: nothing changes =================
def test_high_windows_are_unchanged(high):
    w, h = high.size
    for l in SINGLE + DIGRAPHS:
        i = info(high, l); sc = .3 * h / 182
        assert abs(i['sc'] - sc) < 1e-9, (l, i['sc'], sc)                                    # 30 % of the window height, as before
        assert i['css'] == [round(i['lw'] * sc), round(182 * sc)] and i['cv']['h'] == round(.3 * h), (l, i['css'])
        assert i['kw']['t'] >= i['cv']['b'] and i['kw']['l'] < i['cv']['r'], (l, i['cv'], i['kw'])   # the board stands above the key word
        assert inside(i['go'], i), (l, i['go'])
    if high.size == (360, 740): assert info(high, 'm')['css'] == [147, 222]
    e = info(high, 'abc_a'); assert e['cv']['h'] == round(.3 * h), e['cv']
