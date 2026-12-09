"""#245 (with #242, #243, #244, #246): before a booklet each line was asked as "read the line, tap its picture", with
the wrong pictures from the same booklet. A booklet's pages are about the same things, so a wrong picture usually also
showed a word of the line (*kom ni e ot* with 🏠), and lines like *baba ber* had a symbol (❤️) while 👨🍼 was offered.
Now a line is asked only if its picture shows a word of the line, and the wrong pictures never show something the
booklet talks about: clear pictures of other words. b25 shows the buffalo as 🦬 only."""
import pytest

# for a learner of English: every booklet's picture tasks, drawn `n` times (the wrong pictures are random)
TASKS = """(n) => { ctx = {av: '🦁'}; if (!P()) mkP('en', 'A');
  const tok = s => String(s).toLowerCase().split(/\\s+/).map(w => w.replace(/[^a-z']/g, '')).filter(Boolean);
  const inLine = (x, line) => { const w = tok(luoOf(x)), L = tok(line); return w.length > 0 && L.some((_, i) => w.every((v, j) => L[i + j] === v)); };
  const np = s => String(s).replace(/[\\uFE0F\\u{1F3FB}-\\u{1F3FF}]/gu, '');
  const words = KIND.w.filter(x => x.pic && luoOf(x)), sh = sharedPics(), out = [];
  for (const u of PATH.filter(u => u.kind === 'BK')) {
    const lines = u.ids.map(id => luoOf(I(id))), pics = new Set(u.ids.map(id => np(I(id).pic)));
    const said = words.filter(x => lines.some(l => inLine(x, l)));
    for (let r = 0; r < n; r++) {
      const q = bookSession(u), picks = q.filter(e => e.t === 'pick');
      for (const e of picks) { const st = pickSt(e), wrong = st.opts.filter(o => o !== e.it);
        out.push({u: u.book.id, id: e.it.id, line: luoOf(e.it), mode: st.a + '>' + st.b, n: st.opts.length, right: st.opts.includes(e.it),
          fits: !!OWN[e.it.id] || words.some(x => np(x.pic) === np(e.it.pic) && inLine(x, luoOf(e.it))),
          bad: wrong.filter(o => o.kind !== 'w' || pics.has(np(o.pic)) || said.includes(o) || said.some(y => np(y.pic) === np(o.pic)) || words.some(x => np(x.pic) === np(o.pic) && said.some(y => y.topic === x.topic)) || !kidPic(o, sh)
            || said.some(y => lookAlike(o, y)) || wrong.some(y => y !== o && (lookAlike(o, y) || np(y.pic) === np(o.pic)))).map(o => o.pic + ' ' + luoOf(o)),
          pics: st.opts.map(o => o.pic)}); }
      if (!r) out.push({u: u.book.id, book: q.some(e => e.t === 'book'), first: q[0].t, k: picks.length, ids: picks.map(e => e.it.id)});
    }
  }
  return out; }"""


def tasks(page, n=1):
    r = page.evaluate(TASKS, n)
    return [x for x in r if 'mode' in x], [x for x in r if 'book' in x]


def test_wrong_pictures_never_show_what_the_booklet_talks_about(page):
    picks, books = tasks(page, 8)
    assert len(books) == page.evaluate("() => BOOKS.length") and len(picks) > 8 * 90, (len(books), len(picks))
    assert [x for x in picks if x['mode'] != 'n>p' or not x['right']] == []
    assert [x for x in picks if x['bad']] == [], [x for x in picks if x['bad']][:5]
    assert [x for x in picks if x['n'] != 3] == [], [x for x in picks if x['n'] != 3][:5]


def test_a_line_is_asked_only_if_its_picture_shows_a_word_of_it(page):
    picks, books = tasks(page)
    assert [x for x in picks if not x['fits']] == [], [x for x in picks if not x['fits']][:5]
    ids = {i for b in books for i in b['ids']}
    assert 'bk_b06_3' not in ids                    # baba ber. ❤️ (#246)
    assert 'bk_b07_3' not in ids                    # guok tin. 🐶, while the dog is 🐕
    assert {'bk_b05_0', 'bk_b05_1', 'bk_b05_2', 'bk_b05_3', 'bk_b06_0', 'bk_b25_3', 'bk_b02_3'} <= ids   # mama · kom · pi · ot; baba; liech; kuon (🍚 ~)


def test_b05_chair_is_never_offered_with_the_house(page):
    picks, _ = tasks(page, 40)
    kom = [x for x in picks if x['id'] == 'bk_b05_1']
    assert len(kom) == 40 and not [x for x in kom if '🏠' in x['pics'] or '🏡' in x['pics']], kom[:3]   # #244
    for i in ('bk_b05_0', 'bk_b05_2'):              # #245: mother, water: never the house either
        assert not [x for x in picks if x['id'] == i and '🏠' in x['pics']]


def test_a_category_word_in_the_line_gets_no_picture_of_its_kind(page):
    """Found by the review of #245: *chiemo* (food) stands in b12's lines, and a banana beside the boy or the face fitted
       the line too (about one draw in four); the same with *winyo* (bird) and other birds in b11. No wrong picture comes
       from the topic of a word that stands in the booklet's lines."""
    picks, _ = tasks(page, 40)
    topic = page.evaluate("() => { const t = {}; KIND.w.forEach(x => { if (x.pic) (t[x.pic] = t[x.pic] || []).push(x.topic); }); return t; }")
    own = page.evaluate("() => { const t = {}; PATH.filter(u => u.kind === 'BK').forEach(u => u.ids.forEach(i => t[i] = I(i).pic)); return t; }")
    def beside(book, top):                                      # tasks of the booklet with a wrong picture of that topic
        return [x for x in picks if x['u'] == book and any(top in topic.get(p, []) for p in x['pics'] if p != own[x['id']])]
    assert len([x for x in picks if x['u'] == 'b12']) >= 40 and beside('b12', 'food') == []
    assert len([x for x in picks if x['u'] == 'b11']) >= 40 and beside('b11', 'ani') == []
    assert min(x['n'] for x in picks) == 3                      # still three pictures everywhere


def test_b25_has_no_water_buffalo(page):
    r = page.evaluate("""() => { const u = PATH.find(u => u.id === 'B_bk_b25');
      return {e: u.e, pics: u.ids.map(id => I(id).pic)}; }""")
    assert r['e'] == '🦬' and '🐃' not in ''.join(r['pics']) and set(r['pics'][:2]) == {'🦬'}, r   # #243
    picks, _ = tasks(page, 30)
    b25 = [x for x in picks if x['u'] == 'b25']
    assert b25 and not [x for x in b25 if any('🐃' in p or '🦬' in p for p in x['pics'])], b25[:3]   # #242: no second buffalo
    assert not [x for x in picks if any('🐃' in p for p in x['pics'])]          # nokid (#117): in no booklet task


def test_the_lesson_still_has_its_booklet(page):
    _, books = tasks(page)
    assert all(b['book'] for b in books)
    assert all(b['first'] == ('pick' if b['k'] else 'book') for b in books)
    # a booklet whose lines all lose their picture task starts with the booklet (b06's last line and b07's last line)
    r = page.evaluate("""() => { const u = Object.assign({}, PATH.find(u => u.id === 'B_bk_b06'), {ids: ['bk_b06_3', 'bk_b07_3']});
      const q = bookSession(u); return q.map(e => e.t); }""")
    assert r[0] == 'book' and 'pick' not in r, r
    # and plays through: the booklet's ▶ finishes it
    r = page.evaluate("""() => { const u = Object.assign({}, PATH.find(u => u.id === 'B_bk_b06'), {ids: ['bk_b06_3', 'bk_b07_3']});
      ses = null; startSession(u, bookSession(u)); const t = cur().t; let g = 0;
      while (view === 'ses' && g++ < 20) exDone(true, cur().t === 'book' ? false : undefined); return [t, view]; }""")
    assert r == ['book', 'res'], r


def test_an_own_picture_gives_the_line_its_task_back(page):
    r = page.evaluate("""() => { const u = PATH.find(u => u.id === 'B_bk_b06'), has = () => bookSession(u).some(e => e.t === 'pick' && e.it.id === 'bk_b06_3');
      const before = has(); OWN['bk_b06_3'] = 'test'; const after = has(); delete OWN['bk_b06_3']; return [before, after]; }""")
    assert r == [False, True]
