"""#240: the memory game at level `en` (English words on the cards). A long word ("grandmother") made its column wider
than a third of the board (`1fr` does not shrink below the widest word): the right column was cut off by the window
(the review counted it in 210 of 400 games at 320 px) and the rows grew higher. Now the columns never widen
(`minmax(0,1fr)`) and a word that does not fit its card gets smaller (not below 14 px) or breaks inside the card
(`memFit()`). Words that fit keep their size. The words are computed from the data, not hand-picked."""
import pytest
from conftest import open_page

# a learner of English at stage C (or a learner of Dholuo) who has met every word: then the level is `en` and the pool of
# gameSetup() is every word the level can use
SETUP = """(d) => { ctx = {av: '🦁'}; mkP(d, 'C'); const p = P(); KIND.w.forEach(it => p.prog[it.id] = {b: 0, d: dayN() + 5}); save();
  const g = gameSetup(p, 'memory'); return {lv: g.lv, n: g.pool.length}; }"""
# the 12 words of the pool with the longest texts: `en` = the longest English texts (the issue's rule), `word` = the
# longest single English word ("grandmother": the texts above are phrases that wrap at their spaces), `luo` = the longest
# single Dholuo word (shown under the picture on the other card of each pair)
LONGEST = """(k) => { const pool = gameSetup(P(), 'memory').pool, lw = s => Math.max(...s.split(/\\s+/).map(x => [...x].length));
  const key = {en: it => it.en.length, word: it => lw(it.en), luo: it => lw(luoOf(it))}[k];
  return pool.slice().sort((a, b) => key(b) - key(a) || (a.id < b.id ? -1 : 1)).slice(0, 12).map(it => it.id); }"""
# the 6 words with the shortest texts on both cards (they fit today)
SHORTEST = """() => gameSetup(P(), 'memory').pool.filter(it => !/\\s/.test(luoOf(it)))
  .sort((a, b) => (a.en.length + luoOf(a).length) - (b.en.length + luoOf(b).length) || (a.id < b.id ? -1 : 1)).slice(0, 6).map(it => it.id)"""
# a game with these six words, every card face up (as at the end of the game), then the measurements
BOARD = """async (ids) => { go('memory', {}); const cards = []; ids.forEach(id => { const w = I(id); cards.push({id, t: 'a', w}); cards.push({id, t: 'b', w}); });
  ctx.cards = cards; ctx.matched = new Set(ids); render(); await document.fonts.ready;
  await Promise.all([...document.querySelectorAll('#app img')].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  const box = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, b = document.querySelector('#app .mem');
  return {lv: ctx.lv, W: innerWidth, page: document.documentElement.scrollWidth - document.documentElement.clientWidth, board: box(b),
    cards: [...b.querySelectorAll('.mc')].map(c => { const t = c.querySelector('.mct') || c.lastChild, e = t.nodeType === 1 ? t : c, r = document.createRange(); r.selectNodeContents(t);   // the word (before #240: the card's last text)
      return {txt: c.innerText.replace(/\\s+/g, ' '), box: box(c), inner: [c.getBoundingClientRect().left + c.clientLeft, c.getBoundingClientRect().left + c.clientLeft + c.clientWidth],
        text: box(r), font: parseFloat(getComputedStyle(e).fontSize), fitted: !!(e !== c && e.getAttribute('style')) || /wide|tight/.test(c.className) || /brk/.test(e.className)}; })}; }"""

SIZES = [(320, 568), (360, 740), (412, 860)]


def phone(browser, app_url, w, h):
    mobile = {'has_touch': True, 'is_mobile': True} if w < 700 else {}
    return open_page(browser, app_url, viewport={'width': w, 'height': h}, **mobile)


def check(m, where):
    assert m['lv'] == 'en' and len(m['cards']) == 12, where
    L, T, R, B = m['board']
    assert m['page'] <= 0 and R <= m['W'] + .5, (where, m['board'], m['W'])                 # the board is not wider than the window
    sizes = {(round(c['box'][2] - c['box'][0]), round(c['box'][3] - c['box'][1])) for c in m['cards']}
    assert len(sizes) == 1, (where, sizes, [c['txt'] for c in m['cards']])                     # all cards of one size …
    (cw, ch), = sizes
    assert abs(cw - ch) <= 1, (where, cw, ch)                                                 # … and squares
    for c in m['cards']:
        l, t, r, b = c['box']
        assert L - .5 <= l and r <= R + .5 and T - .5 <= t and b <= B + .5, (where, c)          # every card inside the board
        assert c['text'] and c['font'] >= 14, (where, c)                                        # no word smaller than 14 px
        assert c['inner'][0] - .5 <= c['text'][0] and c['text'][2] <= c['inner'][1] + .5, (where, c)   # no text wider than its card
        assert t - .5 <= c['text'][1] and c['text'][3] <= b + .5, (where, c)                    # nor higher


@pytest.mark.parametrize('d', ['en', 'luo'])
@pytest.mark.parametrize('w,h', SIZES + [(1024, 768)], ids=lambda s: str(s))
def test_the_longest_words_stay_inside_their_cards(browser, app_url, w, h, d):
    """Before: at 320×568 the right column ended at up to 408 px (first board of the longest texts: 345 px), cards 104 to
    125 px and higher than wide; the same at 360 px with Dholuo month names."""
    c, pg = phone(browser, app_url, w, h)
    try:
        s = pg.evaluate(SETUP, d)
        assert s['lv'] == 'en' and s['n'] > 100, s
        for k in ('en', 'word', 'luo'):
            ids = pg.evaluate(LONGEST, k)
            assert len(ids) == 12, ids
            for part in (ids[:6], ids[6:]):
                check(pg.evaluate(BOARD, part), (w, h, d, k, part))
    finally:
        assert pg.errors == [], pg.errors
        c.close()


# today's numbers (measured on main before #240): the width of a card and the size of the text on a board of short words
TODAY = {320: (91, 15), 360: (104, 15), 412: (121, 16.48)}


@pytest.mark.parametrize('w,h', SIZES, ids=lambda s: str(s))
def test_short_words_look_as_before(browser, app_url, w, h):
    c, pg = phone(browser, app_url, w, h)
    try:
        pg.evaluate(SETUP, 'en')
        m = pg.evaluate(BOARD, pg.evaluate(SHORTEST))
        check(m, (w, h))
        cw, f = TODAY[w]
        for card in m['cards']:
            assert round(card['box'][2] - card['box'][0]) == cw and abs(card['font'] - f) < .01, (w, card)
            assert not card['fitted'], (w, card)                                               # memFit() left them alone
    finally:
        assert pg.errors == [], pg.errors
        c.close()


def test_a_tap_hits_the_same_card(browser, app_url):
    """The board while it is played: a tap on a face-down card turns that card, also with long words face up on the board."""
    c, pg = phone(browser, app_url, 320, 568)
    try:
        pg.evaluate(SETUP, 'en')
        ids = pg.evaluate(LONGEST, 'word')[:6]
        pg.evaluate(BOARD, ids)
        pg.evaluate("() => { ctx.matched = new Set(ctx.cards.slice(0, 8).map(x => x.id)); ctx.up = []; render(); }")   # four pairs found
        for i in (8, 11):                                                                       # the left and the right column
            box = pg.evaluate("(i) => { const r = document.querySelectorAll('#app .mc')[i].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }", i)
            pg.mouse.click(*box); pg.wait_for_timeout(50)
            assert i in pg.evaluate("() => ctx.up"), i
    finally:
        assert pg.errors == [], pg.errors
        c.close()
