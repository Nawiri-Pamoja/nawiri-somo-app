"""#276: the list of booklet pictures for the illustrator. The facts come from the built app (tools/booklet_pictures.py),
the briefs are written by hand in design/booklets/briefs.tsv, keyed by page id. A brief names the line it was written
for, so a picture can never silently move to another line: a pull request that edits or moves a booklet line updates
the brief too. Helpers' corrections are not in src/data_books.js, so they never make this fail (sends and deploys go on).
What the tests expect of the real list is read from briefs.tsv, pics/own/ and the app as they are, never written down
here: the next briefs and the first delivered pictures must not turn them red (review of the pull request, finding 1)."""
import hashlib, pathlib, re, subprocess, sys
from conftest import ROOT, build, copy_repo, open_page

sys.path.insert(0, str(ROOT / 'tools'))
from booklet_pictures import make, read_briefs

BRIEFS = ROOT / 'design/booklets/briefs.tsv'
LIST = ROOT / 'design/booklets/LIST.md'
delivered = lambda i, root=ROOT: (pathlib.Path(root) / 'pics/own' / (i + '.svg')).exists()


def static_lines(root=ROOT):
    """page id → the line as it stands in src/data_books.js (with a trailing '?'), in file order"""
    src = (pathlib.Path(root) / 'src/data_books.js').read_text(encoding='utf-8')
    out = {}
    for b in re.findall(r'`([^`]*)`', src.split('const BOOK_BLOCKS', 1)[1]):
        L = b.split('\n'); bid = L[0].split('|')[0]
        for i, l in enumerate(L[1:]): out[f'bk_{bid}_{i}'] = l.split('|')[0].strip()
    return out


def run(root, app, out):
    r = subprocess.run([sys.executable, str(pathlib.Path(root) / 'tools/booklet_pictures.py'), '--app', str(app), '--out', str(out)],
                       cwd=root, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    return pathlib.Path(out).read_text(encoding='utf-8')


def rows(md):
    """page id → the cells of its row"""
    out = {}
    for l in md.splitlines():
        m = re.match(r'\| \d+ \| `(bk_\w+)` \|', l)
        if m:
            assert m.group(1) not in out, 'a page appears twice: ' + m.group(1)
            out[m.group(1)] = [c.strip() for c in re.split(r'(?<!\\)\|', l)[1:-1]]
    return out


def test_briefs_fit_the_booklet_lines():
    briefs, lines = read_briefs(BRIEFS), static_lines()
    assert len(lines) >= 134 and {'bk_b06_0', 'bk_b06_1', 'bk_b06_2', 'bk_b06_3'} <= set(briefs)
    for i, b in briefs.items():
        assert i in lines, f'briefs.tsv: {i} is not a page of src/data_books.js'
        assert b['line'] == lines[i], f"briefs.tsv: {i} was written for {b['line']!r}, the line is now {lines[i]!r}: check the brief"
        assert b['shows'] and '\t' not in ''.join(b.values())
    # the committed list was made after the last change of briefs.tsv (only the hand-written columns are compared:
    # the others follow the app and helpers' corrections)
    r = rows(LIST.read_text(encoding='utf-8'))
    esc = lambda t: t.replace('\\', '\\\\').replace('|', '\\|')
    for i, b in briefs.items():
        assert i in r and r[i][6] == esc(b['shows']) and r[i][7] == esc(b['not']) and r[i][8].startswith(esc(b['note'])), \
            f'design/booklets/LIST.md is older than briefs.tsv ({i}): run python3 tools/booklet_pictures.py'
    assert [i for i in r if i not in briefs and (r[i][6] or r[i][7])] == []


def test_a_briefs_file_saved_by_an_editor_still_reads(tmp_path):
    # a byte-order mark at the start, and the tabs of empty last fields removed with the spaces at the line's end
    f = tmp_path / 'briefs.tsv'
    f.write_text('\ufeffid\tline\tshows\tnot\tnote\nbk_b06_0\tmama ber.\ta mother\nbk_b06_1\tbaba ber.\ta father\tnot a boy\n', encoding='utf-8')
    assert read_briefs(f) == {'bk_b06_0': {'line': 'mama ber.', 'shows': 'a mother', 'not': '', 'note': ''},
                              'bk_b06_1': {'line': 'baba ber.', 'shows': 'a father', 'not': 'not a boy', 'note': ''}}
    f.write_text('id\tline\tshows\tnot\tnote\nbk_b06_0\tmama ber.\n', encoding='utf-8')      # no “must show”: still an error
    try: read_briefs(f); assert False, 'a brief without “must show” was read'
    except ValueError as e: assert 'line 2' in str(e)


def test_the_list_from_the_app(page, app_url, tmp_path):
    md = run(ROOT, ROOT / 'index.html', tmp_path / 'LIST.md')
    r, lines, briefs = rows(md), static_lines(), read_briefs(BRIEFS)
    assert set(r) == set(lines)                                       # one row per page (134 today), none twice
    # what the app says about each page (with helpers' corrections), asked again here
    app = page.evaluate("""() => { const o = {}, w = KIND.w.filter(x => luoOf(x));
      PATH.filter(u => u.kind === 'BK').forEach(u => u.ids.map(I).filter(Boolean).forEach(it => { const t = luoOf(it).trim().replace(/\\.$/, '');
        o[it.id] = {luo: luoOf(it), sure: !!it.sure, own: !!OWN[it.id], word: w.filter(x => luoOf(x) === t).map(x => ({id: x.id, own: !!OWN[x.id]}))}; }));
      return o; }""")
    assert set(app) == set(r)
    n = {'delivered': 0, 'reuse': 0, 'to draw': 0}
    for i, c in r.items():
        a, b = app[i], briefs.get(i)
        want = 'delivered' if delivered(i) else 'reuse' if a['word'] else 'to draw'
        assert c[10] == want and a['own'] == delivered(i), (i, c)
        n[want] += 1
        assert c[2] == a['luo'].replace('|', '\\|') + ('' if a['sure'] else ' *(unsure)*'), (i, c)
        assert c[5] in ('✓', '–') and c[9] == f'`pics/own/{i}.svg`', (i, c)
        assert (c[6], c[7]) == ((b['shows'].replace('|', '\\|'), b['not'].replace('|', '\\|')) if b else ('', '')), (i, c)
        assert ('no brief yet' in c[8]) == (want == 'to draw' and not b), (i, c)   # a page to draw without a brief says so
        if want == 'reuse':                                           # a one-word line: its word's picture, and whether that is drawn
            assert any(f"pics/own/{w['id']}.svg" in c[8] and ('is not drawn yet' in c[8]) == (not w['own']) for w in a['word']), (i, c)
    assert n['reuse'] and n['to draw']
    # the booklets in course order (PATH), in blocks of four
    order = page.evaluate("() => PATH.filter(u => u.kind === 'BK').map(u => u.book.id)")
    assert re.findall(r'^### Booklet \d+: (b\d+) ', md, re.M) == order
    assert re.findall(r'^## Block (\d+): booklets (\d+)–(\d+)', md, re.M)[:2] == [('1', '1', '4'), ('2', '5', '8')]
    assert f'- Pages: {len(lines)}' in md and f'- Briefs written: {len(briefs)}' in md and f"- Delivered: {n['delivered']}" in md
    assert 'about 74 px in the picture task' in md                    # the size is measured in test_a_delivered_page_picture


def test_a_delivered_page_picture(browser, app_url, tmp_path):
    # a page that is to draw and has no picture task today (looked up in a list made now, so the next delivered
    # pictures do not change this test): with its own file it is `delivered` and gets its task
    was = rows(run(ROOT, ROOT / 'index.html', tmp_path / 'before.md'))
    pid = next(i for i, c in was.items() if c[10] == 'to draw' and c[5] == '–' and not delivered(i))
    other = next(i for i in was if i != pid and i.rsplit('_', 1)[0] == pid.rsplit('_', 1)[0])
    root = copy_repo(tmp_path / 'repo')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect x="8" y="8" width="80" height="80" fill="#e8a33d"/></svg>'
    (root / 'pics/own' / (pid + '.svg')).write_text(svg)
    build(root)
    v = hashlib.sha1(svg.encode()).hexdigest()[:8]
    r = rows(run(root, root / 'index.html', tmp_path / 'LIST.md'))
    assert r[pid][10] == 'delivered' and r[pid][5] == '–'            # the task column: without the own picture
    assert r[other][10] == was[other][10]                             # the other pages of the booklet stay as they were
    c, pg = open_page(browser, (root / 'index.html').as_uri(), viewport={'width': 360, 'height': 616})
    got = pg.evaluate("""async(pid)=>{ctx={av:'🦁'};mkP('en','A');const u=PATH.find(u=>u.id==='B_bk_'+pid.split('_')[1]);
      const q=bookSession(u), e=q.find(e=>e.t==='pick'&&e.it.id===pid), src=()=>[...document.querySelectorAll('#exb img.emo')].map(i=>i.getAttribute('src'));
      startSession(u,[e]);await wait(300);const task=src();
      const box=[...document.querySelectorAll('#exb img.emo')].filter(i=>i.getAttribute('src').includes(pid)).map(i=>Math.round(i.getBoundingClientRect().width));
      startSession(u,[{t:'book',u}]);await wait(300);
      const page=[...document.querySelectorAll('#exb img.emo')].filter(i=>i.getAttribute('src').includes(pid)).map(i=>Math.round(i.getBoundingClientRect().width));
      return {task, box, page, book:src(), loaded:[...document.querySelectorAll('#exb img.emo')].every(i=>i.complete&&i.naturalWidth>0)}}""", pid)
    own = 'pics/own/%s.svg?v=%s' % (pid, v)
    assert own in got['task'], got                                    # the line got its picture task back (bookPicks, OWN)
    assert own in got['book'] and got['book'].count(own) == 1 and got['loaded'], got
    # the sizes the list tells the illustrator (“about 74 px” in the task, “about 46 px” on the page)
    assert got['box'] and 64 <= max(got['box']) <= 84 and got['page'] and all(40 <= x <= 52 for x in got['page']), (got['box'], got['page'])   # 74 and 46 px on 10 Dec 2026
    assert pg.errors == [], pg.errors
    c.close()


def test_the_warnings():
    # a helper corrected a line after its brief was written, a brief for a page that is gone, a page without a brief
    ln = lambda i, luo, sure=True: {'id': i, 'luo': luo, 'en': 'x', 'pic': '🏠', 'sure': sure, 'task': False, 'own': False}
    data = {'words': [{'id': 'home_house', 'luo': 'ot', 'pic': '🏠', 'own': False}, {'id': 'home_chair', 'luo': 'kom', 'pic': '🪑', 'own': True}],
            'books': [{'n': 1, 'idx': 4, 'uid': 'B_bk_b99', 'id': 'b99', 'luo': 'ot', 'en': 'House',
                       'lines': [ln('bk_b99_0', 'ot.'), ln('bk_b99_1', 'ma en ot.'), ln('bk_b99_2', 'kom tin.', False), ln('bk_b99_3', 'kom.')]}]}
    briefs = {'bk_b99_1': {'line': 'ma en kom.', 'shows': 'a house', 'not': '', 'note': ''},
              'bk_b88_0': {'line': 'kom.', 'shows': 'a chair', 'not': '', 'note': ''}}
    md = make(data, briefs, 'commit `abc`', '2026-12-10')
    r = rows(md)
    assert r['bk_b99_0'][10] == 'reuse' and 'the word picture `pics/own/home_house.svg` (#75) is not drawn yet' in r['bk_b99_0'][8]
    assert r['bk_b99_3'][10] == 'reuse' and 'copy `pics/own/home_chair.svg`' in r['bk_b99_3'][8] and 'not drawn' not in r['bk_b99_3'][8]
    assert '1 pictures to draw' not in md and '2 pictures to draw, 2 to copy from a word picture (1 of these word pictures is not drawn yet).' in md
    assert '- Word pictures that one-word pages wait for and that are not drawn yet: 1' in md
    assert 'check the brief' in r['bk_b99_1'][8] and r['bk_b99_1'][10] == 'to draw'
    assert 'no brief yet' in r['bk_b99_2'][8] and r['bk_b99_2'][2] == 'kom tin. *(unsure)*'
    top = md.split('## Block')[0]
    assert '`bk_b99_1`: the line is now `ma en ot.`' in top and '`bk_b88_0`: there is a brief but no such page' in top
    assert 'booklet 1 (b99): `bk_b99_2`' in top and '- Briefs written: 1' in top
