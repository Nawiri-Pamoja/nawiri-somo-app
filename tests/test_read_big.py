"""#213: the Dholuo a learner of English reads before tapping its picture (`pick` `n>p` of a stage-B reading task: the first
   reading of a word in a letter lesson, #161, the reading reviews, booklets, the review 🔁, the reading check) was the
   smallest thing on the screen: 26 px in `--clay`. Now it is big and dark in the handwriting style: a word as big as fits
   on one line (46 px on a phone), a booklet line with spaces smaller and wrapping. Learners of Dholuo keep their prompt."""
import pytest
from conftest import open_page

# the word (or line) of the prompt: its font size, the number of lines and whether it stays inside its card and the window
TEXT = """() => { const c = document.querySelector('#exb .card.prompt'), w = c.querySelector('.rdw .hand, .nt');
  const rg = document.createRange(); rg.selectNodeContents(w); const b = rg.getBoundingClientRect(), cr = c.getBoundingClientRect();
  return {t: w.textContent, fs: parseFloat(getComputedStyle(w).fontSize), lines: new Set([...rg.getClientRects()].map(r => Math.round(r.top))).size,
    inside: b.left >= cr.left - .5 && b.right <= cr.right + .5 && b.top >= cr.top - .5 && b.bottom <= cr.bottom + .5,
    wide: document.documentElement.scrollWidth > innerWidth, color: getComputedStyle(w).color}; }"""
# one reading task alone in a session (a learner of English in stage B), measured once the font is there
# (s: an item id, or a Dholuo word. Several entries can share one Dholuo word, and one without a usable picture gives
# no task: then the screen of the task before would be measured. So `want` is returned and compared with the screen.)
ONE = """async ([s, cmp]) => { const it = I(s) || KIND.w.find(x => luoOf(x) === s); if (!it) return {missing: s}; ses = null;
  startSession(PATH[0], [Object.assign(pk(it, 'n>p', null, 3, 1), {first: true})]); window.scrollTo(0, 0); await document.fonts.ready;
  return Object.assign((0, eval)('(' + cmp + ')')(), {it: it.id, want: luoOf(it)}); }"""
EN = "() => { ctx = {av: '🦁'}; mkP('en', 'B'); }"
# every word any letter lesson can ask as a first reading (generated as in test_read_first.py)
# (A lesson draws 4 of its words by chance. 8 lessons per letter missed a few words each time: marateng' in about one
#  run of ten, and then the test failed. 150 lessons per letter give every word, each time: 176, about 5 s.)
FIRST = """() => { const s = new Set(); PATH.filter(u => u.kind === 'LT').forEach(u => { for (let k = 0; k < 150; k++) letterSession(u).forEach(e => { if (e.first) s.add(e.it.id); }); }); return [...s].map(id => [id, luoOf(I(id))]); }"""
CLAY = "() => { const e = document.createElement('i'); e.style.color = 'var(--clay)'; document.body.appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c; }"


def phone(browser, app_url, w, h):
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
    pg.evaluate(EN)
    return c, pg


@pytest.mark.parametrize('w', [360, 320])
def test_a_short_word_is_big_and_on_one_line(browser, app_url, w):
    """Before: 26 px at 360 and at 320 px, in --clay."""
    c, pg = phone(browser, app_url, w, 740)
    clay = pg.evaluate(CLAY)
    for s in ['mama', 'ot', 'it', 'kom', 'mtoka']:
        r = pg.evaluate(ONE, [s, TEXT])
        assert 'missing' not in r, r
        assert r['fs'] >= 44 and r['lines'] == 1 and r['inside'] and not r['wide'], (w, r)
        assert r['color'] != clay, (w, r)                                          # dark like the key word, not the known language's colour
    assert pg.errors == [], pg.errors
    c.close()


def test_every_first_reading_fits_one_line_at_320(browser, app_url):
    c, pg = phone(browser, app_url, 320, 568)
    words = pg.evaluate(FIRST)
    assert len(words) > 170 and {"marateng'", 'nyithindo', 'pilipili'} <= {w for _, w in words}, len(words)
    bad, sizes = [], []
    for i, s in words:                                                              # the item the lesson asks, by its id
        r = pg.evaluate(ONE, [i, TEXT])
        sizes.append(r.get('fs'))
        if 'missing' in r or r['t'].strip() != s or not (r['fs'] >= 34 and r['lines'] == 1 and r['inside'] and not r['wide']): bad.append(r)
    assert bad == [], bad[:5]
    assert pg.errors == [], pg.errors
    c.close()


def test_a_booklet_line_wraps_inside_its_card(browser, app_url):
    c, pg = phone(browser, app_url, 320, 568)
    r = pg.evaluate("""async (cmp) => { const out = []; await document.fonts.ready;
      for (const u of PATH.filter(u => u.kind === 'BK')) for (const e of bookSession(u).filter(e => e.t === 'pick' && /\\s/.test(luoOf(e.it).trim()))) {
        ses = null; startSession(u, [e]); window.scrollTo(0, 0); out.push((0, eval)('(' + cmp + ')')()); }
      return out; }""", TEXT)
    assert len(r) > 50, len(r)
    assert [x for x in r if not x['inside'] or x['wide']] == [], [x for x in r if not x['inside'] or x['wide']][:5]
    assert max(x['lines'] for x in r) >= 2                                          # a long line wraps (not cut, not wider)
    assert pg.errors == [], pg.errors
    c.close()


SMALL = [(360, 616), (360, 560), (320, 568)]
BOXES = """() => [...document.querySelectorAll('#exb .card, #exb .opt')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })"""

@pytest.mark.parametrize('size', SMALL, ids=lambda s: f'{s[0]}x{s[1]}')
def test_next_after_a_wrong_first_reading_is_inside_the_window(browser, app_url, size):
    c, pg = phone(browser, app_url, *size)
    for uid in ['B_l_m', 'B_l_k', 'B_l_ny']:
        pg.evaluate("""async (id) => { const u = PATH.find(x => x.id === id), q = sessionFor(u); ses = null; startSession(u, q.slice(q.findIndex(e => e.first)));
          window.scrollTo(0, 0); await document.fonts.ready; }""", uid)
        pg.wait_for_function("() => [...document.querySelectorAll('#exb img')].every(i => i.complete)")
        assert pg.evaluate("() => cur().first && !!document.querySelector('#exb .rdw .hand.lg')"), uid
        before = pg.evaluate(BOXES)
        pg.locator('#exb .opt').nth(pg.evaluate("() => cur().st.opts.findIndex(o => o.id !== cur().it.id)")).click(); pg.wait_for_timeout(200)
        g = pg.evaluate("() => { const r = document.querySelector('#exb button.go').getBoundingClientRect(); return [r.top, r.bottom, innerHeight, scrollY]; }")
        assert 0 <= g[0] and g[1] <= g[2] and g[3] == 0, (uid, size, g)
        assert pg.evaluate(BOXES) == before, uid                                   # #31: a tap moves no card
    assert pg.errors == [], pg.errors
    c.close()


PICS_IN = """() => [...document.querySelectorAll('#exb .opt')].every(o => { const r = o.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth; })"""

def test_review_and_reading_check_at_320(browser, app_url):
    c, pg = phone(browser, app_url, 320, 568)
    # the review 🔁 of a child who passed every letter lesson: its reading tasks (n>p, up to 4 pictures)
    seen = pg.evaluate("""async ([cmp, pics]) => { const p = P(); LIT_SEQ.forEach(l => p.stars[PATH.find(u => u.kind === 'LT' && u.l === l).id] = 3);
      KIND.w.forEach(it => p.prog[it.id] = {b: 0, d: 0}); await document.fonts.ready; const out = [];
      for (let i = 0; i < 80 && out.length < 12; i++) { const q = reviewSession(p); ses = null; startSession({id: null}, q);
        for (let k = 0; k < q.length; k++) if (q[k].t === 'pick' && q[k].mode === 'n>p') { ses.i = k; render(); window.scrollTo(0, 0);
          out.push(Object.assign((0, eval)('(' + cmp + ')')(), {pics: (0, eval)('(' + pics + ')')(), n: cur().st.opts.length})); } }
      return out; }""", [TEXT, PICS_IN])
    assert len(seen) >= 6, seen
    bad = [r for r in seen if not (r['fs'] >= 34 and r['lines'] == 1 and r['inside'] and r['pics'])]
    assert bad == [], bad[:5]
    # the words part of the reading check
    pg.evaluate("() => { startCheck(P().id); }")
    seen = pg.evaluate("""async ([cmp, pics]) => { await document.fonts.ready; const out = [];
      ses.q.forEach((e, k) => { if (e.part === 'words' && e.t === 'pick' && out.length < 12) { ses.i = k; render(); window.scrollTo(0, 0);
        out.push(Object.assign((0, eval)('(' + cmp + ')')(), {pics: (0, eval)('(' + pics + ')')()})); } });
      return out; }""", [TEXT, PICS_IN])
    assert len(seen) >= 6, seen
    bad = [r for r in seen if not (r['fs'] >= 34 and r['lines'] == 1 and r['inside'] and r['pics'])]
    assert bad == [], bad[:5]
    assert pg.errors == [], pg.errors
    c.close()


def test_a_learner_of_dholuo_sees_the_prompt_as_before(page):
    page.evaluate("() => { ctx = {av: '🦁'}; mkP('luo', 'C'); ses = null; startSession(PATH[0], [pk(I('ani_dog'), 'n>p', null, 3, 1)]); }")
    r = page.evaluate("() => ({rd: !!document.querySelector('#exb .rdw'), nt: (document.querySelector('#exb .card.prompt .nt.big') || {}).textContent, a: cur().st.a})")
    assert r['a'] == 'n' and not r['rd'] and r['nt'], r
    # and an English word to read (`t>p`) stays as it is for a learner of English
    page.evaluate("() => { mkP('en', 'C'); ses = null; startSession(PATH[0], [Object.assign(pk(I('ani_dog'), 't>p'), {silent: true})]); }")
    assert page.evaluate("() => !document.querySelector('#exb .rdw') && !!document.querySelector('#exb .card.prompt .tt')")
