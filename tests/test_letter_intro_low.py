"""#195: the letter introduction on a low window (lower than 700 px: small phones, a browser tab, a tablet held sideways).

Before, the board got 30 % of the window height: the letter to trace was 7–8 mm high, a stroke 3 mm beside the line was
not counted, and ▶ was below the window. Now the board stands on the left, as tall as the window allows, and the key
word and the syllables on the right; a digraph on a narrow window keeps the board above with 44 % of the height, and
the finished tracing brings ▶ into view. From 700 px on digraphs and English letters keep the board above with 30 %.
#259: a single letter did so too and was smaller just above 700 px than just below (a: 13.6 mm at 360×690, 9.3 mm at
360×710). From 700 px on its board stands on the left when that gives a letter at least 1 mm (6 CSS px of x-height)
higher than the board above would give; otherwise it stays above.
#212: a child who cannot finish got nothing there: the board's three ways out (three misses, three strokes without effect,
the second replay after taps) show the ▶ of a writing screen, which the introduction does not have. Now they bring the
introduction's ▶ into view too, once and without the pulse.
1 mm = 6.3 CSS px (Android: 160 px per inch). All inputs are fixed (no random numbers)."""
import pytest
from conftest import open_page
from test_writing_check import fine
from test_writing_touch import part

LOW = [(360, 560), (360, 640), (320, 568), (1024, 552)]
HIGH = [(360, 740), (412, 860)]
# #259, 700 px and higher. BIG: the board on the left gives the bigger letter (x-height in mm at least …; before 9.3–12.6 mm)
BIG = {(360, 710): 11.5, (360, 740): 11.5, (360, 800): 11.5, (412, 915): 15, (600, 960): 15, (1024, 768): 15}
ABOVE = {(800, 1232): None, (320, 900): ['m']}   # the board above gives the bigger or nearly the same letter (None: all 21)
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
    btn: [...document.querySelectorAll('#exb button')].map(__liRect), o: cv._map(0, 0), W: window.innerWidth, H: window.innerHeight, docW: document.documentElement.scrollWidth, strokes: cv._strokes};
};
window.__liDraw = (cv, pts) => { const r = cv.getBoundingClientRect();
  const ev = (type, p) => { const [x, y] = cv._map(p[0], p[1]);
    cv.dispatchEvent(new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 1, bubbles: true, cancelable: true, isPrimary: true, pointerType: 'touch'})); };
  ev('pointerdown', pts[0]); for (const p of pts.slice(1)) ev('pointermove', p); ev('pointerup', pts[pts.length - 1]); };
// trace the letter of the introduction with these strokes (one pen-down each); the state of the board afterwards
window.__liTrace = async (l, strokes) => { const cv = await __liOpen(l);
  for (const s of strokes) { __liDraw(cv, s); if (cur().wst.st.ok) break; }
  const st = cur().wst.st; return {ok: st.ok, miss: st.miss, cur: st.cur}; };
// #212: every scrolling the app asks for is counted (▶ comes into view with window.scrollBy), and every scrolling that
// has ended (`scrollend`; a browser without it: -1, then only the place of ▶ says that it is over)
window.__liScrolls = 0; { const by = window.scrollBy; window.scrollBy = function () { __liScrolls++; return by.apply(window, arguments); }; }
window.__liEnds = 0; document.addEventListener('scrollend', () => __liEnds++);
// the events of a scrolling that is over (the page put to the top) are sent with the next pictures: let them pass
window.__liFrames = async () => { for (let k = 0; k < 3; k++) await new Promise(requestAnimationFrame); };
window.__liTop = async () => { window.scrollTo(0, 0); await __liFrames(); return window.scrollY; };
window.__liCv = () => [...document.querySelectorAll('#exb .wcv')].pop();
window.__liIdle = cv => new Promise(done => { const f = () => cv._replay() ? requestAnimationFrame(f) : done(); f(); });   // a replay has ended
window.__liState = () => { const st = cur().wst.st, b = document.querySelector('#exb .go');
  return {ok: st.ok, miss: st.miss, cur: st.cur, idle: st.idle || 0, reps: st.reps || 0, replay: __liCv()._replay(), go: __liRect(b), pulse: b.classList.contains('pulse'),
    scrolls: __liScrolls, ends: 'onscrollend' in window ? __liEnds : -1, y: window.scrollY, H: window.innerHeight, W: window.innerWidth, t: cur().t, at: ses.i}; };
// pen-downs on the board that is open, one after the other; `wait`: the replay that runs ends before each of them
window.__liMore = async (strokes, wait) => { const cv = __liCv(); await __liFrames(); __liEnds = 0;
  for (const s of strokes) { if (wait) await __liIdle(cv); __liDraw(cv, s); }
  return __liState(); };
window.__liPlay = async (l, strokes, wait) => { await __liOpen(l); __liScrolls = 0; return __liMore(strokes, wait); };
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

@pytest.fixture(params=list(BIG), ids=lambda s: f'{s[0]}x{s[1]}')
def big(browser, app_url, request):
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

# ================= #212: a child who cannot finish gets ▶ into view too =================
def edges(i):
    """the board's edges in model units: left, top, width, height"""
    return -i['o'][0] / i['sc'], -i['o'][1] / i['sc'], i['css'][0] / i['sc'], i['css'][1] / i['sc']
def miss_line(i):
    """a line across the board, 1 mm inside its lower edge (its upper edge where the first stroke goes below the base line): a ✗"""
    x0, y0, w, h = edges(i); mm = PX_MM / i['sc']
    y = y0 + h - mm if max(p[1] for p in i['strokes'][0]) <= 110 else y0 + mm
    return fine([[[x0 + mm, y], [x0 + w - mm, y]]])[0]
def short_bit(i): return part(i['strokes'][0], 0, 4 * PX_MM / i['sc'])   # the first 4 mm of the first stroke: no stroke, no ✗, not a tap
def tap_dot(i): return [i['strokes'][0][0]]                               # a tap on the start dot
# the board's ways out: the pen-downs, and the board afterwards (misses, strokes without effect, replays after taps).
# Taps: the third brings the first replay, the fourth stops it and is not counted (as in test_writing_touch.py), the
# seventh brings the second replay; nothing has to be waited for. Six taps with the first replay played to its end: below.
WAYS = {'three misses': (lambda i: [miss_line(i)] * 3, (3, 0, 0)),
        'three strokes without effect': (lambda i: [short_bit(i)] * 3, (0, 3, 0)),
        'the second replay after taps': (lambda i: [tap_dot(i)] * 7, (0, 0, 2))}
WAY_IDS = ['misses', 'strokes', 'taps']
INSIDE = ['a', 'l', 'p', 'w']   # single letters; the first stroke of p goes below the base line (the line for a miss is then at the top)
def play(pg, l, strokes, wait=False): return pg.evaluate("([l, s, w]) => __liPlay(l, s, w)", [l, strokes, wait])
def more(pg, strokes): return pg.evaluate("s => __liMore(s)", strokes)
def state(pg): return pg.evaluate("() => __liState()")
def stuck(r, want): return not r['ok'] and r['cur'] == 0 and (r['miss'], r['idle'], r['reps']) == want and r['t'] == 'lintro' and r['at'] == 0
def scrolled(pg, pulse):
    """waits for the end of the scrolling since the last pen-downs (the browser's `scrollend`, no fixed time): ▶ then ends
    16 px above the lower edge of the window (the pulse grows it by up to 2 px)"""
    pg.wait_for_function("""pulse => { const b = document.querySelector('#exb .go'), r = b.getBoundingClientRect(), d = innerHeight - 16 - r.bottom;
      return (__liEnds > 0 || !('onscrollend' in window)) && b.classList.contains('pulse') === pulse && r.top >= 0 && d >= -3 * pulse - 1 && d <= 1; }""", arg=pulse, timeout=5000)
    return state(pg)

@pytest.mark.parametrize('way', WAYS, ids=WAY_IDS)
def test_a_way_out_of_the_board_brings_next_into_view(phone, way):   # before #212: nothing scrolled, only a swipe up showed ▶
    make, want = WAYS[way]
    for l in DIGRAPHS:
        i = info(phone, l)
        assert i['go']['b'] > i['H'], (l, i['go'])                       # before anything is drawn ▶ is below the window
        r = play(phone, l, make(i))
        assert stuck(r, want), (l, r)                                    # nothing is traced, the screen is still the introduction
        assert r['scrolls'] == 1, (l, r)
        r = scrolled(phone, False)                                       # ▶ is completely inside the window and does not pulse
        assert inside(r['go'], r) and not r['pulse'] and stuck(r, want), (l, r)

def test_six_taps_bring_next_into_view(phone):   # the first replay plays to its end, as in test_writing_touch.py (slow: one digraph)
    i = info(phone, 'ch'); p = tap_dot(i)
    r = play(phone, 'ch', [p] * 3)
    assert stuck(r, (0, 0, 1)) and r['replay'] and r['scrolls'] == 0 and r['y'] == 0, r   # the first replay: nothing scrolls yet
    r = phone.evaluate("s => __liMore(s, true)", [p] * 3)
    assert stuck(r, (0, 0, 2)) and r['replay'] and r['scrolls'] == 1, r
    r = scrolled(phone, False)
    assert inside(r['go'], r) and not r['pulse'] and stuck(r, (0, 0, 2)), r

def test_the_way_out_scrolls_once_and_a_finished_tracing_still_pulses(phone):
    for l in ('ch', "ng'"):                                              # ng': the longest way to ▶ at 320×568
        i = info(phone, l); line = miss_line(i)
        play(phone, l, [line] * 3); scrolled(phone, False)
        assert phone.evaluate("() => __liTop()") == 0, l                 # the child scrolls back to see the whole board and tries again
        r = more(phone, [line])
        assert stuck(r, (4, 0, 0)) and r['scrolls'] == 1 and r['y'] == 0 and r['go']['b'] > r['H'], (l, r)   # the page stays where the child put it
        r = more(phone, fine(i['strokes']))
        assert r['ok'], (l, r)
        r = scrolled(phone, True)                                        # the finished tracing: the page scrolls and ▶ pulses, as before
        assert r['scrolls'] == 2 and r['t'] == 'lintro', (l, r)

@pytest.mark.parametrize('way', WAYS, ids=WAY_IDS)
def test_a_way_out_scrolls_nothing_where_next_is_inside_the_window(low, way):   # single letters, and digraphs on a wide window
    make, want = WAYS[way]
    for l in INSIDE + (DIGRAPHS if low.size[0] >= 700 else []):   # that ▶ is inside for every single letter: test_next_is_inside_the_window
        i = info(low, l); r = play(low, l, make(i))
        assert stuck(r, want), (l, r)
        assert r['scrolls'] == 0 and r['y'] == 0 and inside(r['go'], r) and not r['pulse'], (l, r)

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

# ================= windows of 700 px and higher =================
def above(i, h):
    """the board stands above the key word and has the size it had before #259: 30 % of the window height"""
    sc = .3 * h / 182
    return (not i['side'] and abs(i['sc'] - sc) < 1e-9 and i['css'] == [round(i['lw'] * sc), round(182 * sc)] and i['cv']['h'] == round(.3 * h)
            and i['kw']['t'] >= i['cv']['b'] and i['kw']['l'] < i['cv']['r'])

@pytest.mark.parametrize('size', HIGH + [(600, 960), (1024, 768), (800, 1232)], ids=lambda s: f'{s[0]}x{s[1]}')
def test_digraphs_and_english_letters_are_unchanged_on_high_windows(browser, app_url, size):   # as before #259
    c, pg = opened(browser, app_url, size); h = size[1]
    for l in DIGRAPHS:
        i = info(pg, l)
        assert above(i, h), (l, i['sc'], i['css'], i['cv'], i['kw'])
        assert inside(i['go'], i), (l, i['go'])
    e = info(pg, 'abc_a'); assert e['cv']['h'] == round(.3 * h), e['cv']
    assert pg.errors == [], pg.errors
    c.close()

# ----- #259: single letters, the board on the left whenever that gives the bigger letter -----
def test_the_letter_is_big_on_high_windows(big):   # before: 9.3–10.5 mm at a width of 360 px, 10.0–12.6 mm on the wider windows
    need = BIG[big.size]
    small = [(l, round(i['mm'], 1)) for l in SINGLE for i in [info(big, l)] if i['mm'] < need]
    assert not small, (need, small)

def sized(pg, w, h):
    """another window size for the same page; the size of the board is set when the screen is drawn"""
    pg.set_viewport_size({'width': w, 'height': h})
    pg.wait_for_function("([w, h]) => innerWidth === w && innerHeight === h", arg=[w, h], timeout=5000)

def test_no_drop_at_700_px(browser, app_url):   # before: every letter, a 13.6 → 9.3 mm
    c, pg = opened(browser, app_url, (360, 690))
    low = {l: info(pg, l)['mm'] for l in SINGLE}
    sized(pg, 360, 710)
    drop = [(l, round(low[l], 1), round(i['mm'], 1), i['H']) for l in SINGLE for i in [info(pg, l)] if i['mm'] < low[l] - 1e-6 or i['H'] != 710]
    assert not drop, drop
    assert pg.errors == [], pg.errors
    c.close()

def test_no_letter_gets_much_smaller_when_the_window_gets_higher(browser, app_url):   # before: 3.6–4.9 mm smaller from 680 to 700 px
    c, pg = opened(browser, app_url, (360, 560))
    last, drop, sides = None, [], {}
    for h in range(560, 1001, 20):
        sized(pg, 360, h)
        now = {l: info(pg, l) for l in SINGLE}
        assert all(i['H'] == h and i['W'] == 360 for i in now.values()), h
        if last: drop += [(l, h - 20, round(last[l]['mm'], 2), h, round(i['mm'], 2)) for l, i in now.items() if i['mm'] < last[l]['mm'] - 1]
        sides[h] = ''.join(l for l, i in now.items() if i['side']); last = now
    assert not drop, drop
    # the rule decides, not a fixed height: at 1,000 px the wide letters (above: 13.1 mm, on the left 12.0) stand above, the narrow ones (on the left 16.6 mm) on the left
    assert sides[700] == sides[840] == ''.join(SINGLE) and set('mw') & set(sides[1000]) == set() and set('ilj') <= set(sides[1000]), sides
    assert pg.errors == [], pg.errors
    c.close()

def test_everything_is_reachable_on_high_windows(big):
    bad = []
    for l in SINGLE:
        i = info(big, l); syl = i['btn'][1:-1]
        assert i['side'] and len(i['btn']) >= 3 and abs(i['btn'][0]['t'] - i['kw']['t']) < .5 and abs(i['btn'][-1]['b'] - i['go']['b']) < .5, (l, i['btn'])   # the key word, the syllables, ▶
        if not inside(i['go'], i): bad.append((l, '▶ is not completely inside the window', i['go']))
        if not inside(i['kw'], i) or min(i['kw']['w'], i['kw']['h']) < 56 - .5: bad.append((l, 'the key word', i['kw']))
        if not (i['kwFit'] and within(i['word'], i['kw']) and within(i['kw'], i['card']) and i['word']['h'] < 1.7 * i['font']): bad.append((l, 'the key word is cut off', i['text'], i['kw'], i['word']))
        if not all(inside(b, i) and within(b, i['card']) and min(b['w'], b['h']) >= 56 - .5 for b in syl): bad.append((l, 'a syllable button', syl))
        if i['docW'] > i['W'] or i['card']['l'] < 0 or i['card']['r'] > i['W']: bad.append((l, 'the card is wider than the window', i['card']))
        if not within(i['cv'], i['card']) or not inside(i['cv'], i): bad.append((l, 'the board leaves the card or the window', i['cv']))
        if abs(i['cv']['w'] - i['css'][0]) > .5 or abs(i['cv']['h'] - i['css'][1]) > .5: bad.append((l, 'the board is squeezed', i['cv'], i['css']))
        if not (i['cv']['r'] <= i['kw']['l'] and min(b['l'] for b in i['btn'][:-1]) >= i['cv']['r']): bad.append((l, 'the board does not stand beside the buttons', i['cv'], i['kw']))
    assert not bad, bad

def test_quick_edit_pen_does_not_cover_the_key_word_on_high_windows(big):   # the ✎ stands in the buttons' column, as on a low window
    bad = []
    for l in SINGLE:
        i = info(big, l, True)
        assert i['pen'] and i['side'], l
        if not (apart(i['pen'], i['kw']) and within(i['pen'], i['card']) and apart(i['pen'], i['cv']) and inside(i['go'], i)): bad.append((l, i['pen'], i['kw'], i['cv'], i['go']))
    info(big, 'a')                                                       # quick edit off again
    assert not bad, bad

@pytest.mark.parametrize('size', list(ABOVE), ids=lambda s: f'{s[0]}x{s[1]}')
def test_the_board_stays_above_where_that_gives_the_bigger_letter(browser, app_url, size):
    c, pg = opened(browser, app_url, size)
    for l in ABOVE[size] or SINGLE:
        i = info(pg, l)
        assert above(i, size[1]), (l, i['side'], i['sc'], i['css'], i['cv'], i['kw'])   # where it stood and as big as before #259
        assert inside(i['go'], i), (l, i['go'])
    if size == (800, 1232): assert abs(info(pg, 'a')['mm'] - 16.1) < .05   # on the left it would be 16.6 mm: less than 1 mm more
    if size == (320, 900): assert abs(info(pg, 'm')['mm'] - 11.8) < .05    # on the left about 9.4 mm
    assert pg.errors == [], pg.errors
    c.close()

def test_a_way_out_scrolls_nothing_on_high_windows(high):   # #212: ▶ is inside the window from the start
    for l in INSIDE + DIGRAPHS:
        i = info(high, l); r = play(high, l, [miss_line(i)] * 3)
        assert stuck(r, (3, 0, 0)) and r['scrolls'] == 0 and r['y'] == 0 and inside(r['go'], r) and not r['pulse'], (l, r)
