"""#276: the list of booklet pictures for the illustrator. The facts come from the built app (tools/booklet_pictures.py),
the briefs are written by hand in design/booklets/briefs.tsv, keyed by page id. A brief names the line it was written
for, so a picture can never silently move to another line: a pull request that edits or moves a booklet line updates
the brief too. Helpers' corrections are not in src/data_books.js, so they never make this fail (sends and deploys go on)."""
import hashlib, pathlib, re, subprocess, sys
from conftest import ROOT, build, copy_repo, open_page

sys.path.insert(0, str(ROOT / 'tools'))
from booklet_pictures import make, read_briefs

BRIEFS = ROOT / 'design/booklets/briefs.tsv'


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
    assert len(lines) >= 134 and 'bk_b06_3' in lines and lines['bk_b06_3'] == 'baba ber.?'
    assert {'bk_b06_0', 'bk_b06_1', 'bk_b06_2', 'bk_b06_3'} <= set(briefs)
    for i, b in briefs.items():
        assert i in lines, f'briefs.tsv: {i} is not a page of src/data_books.js'
        assert b['line'] == lines[i], f"briefs.tsv: {i} was written for {b['line']!r}, the line is now {lines[i]!r}: check the brief"
        assert b['shows'] and '\t' not in ''.join(b.values())


def test_the_list_from_the_app(page, app_url, tmp_path):
    md = run(ROOT, ROOT / 'index.html', tmp_path / 'LIST.md')
    r, lines, briefs = rows(md), static_lines(), read_briefs(BRIEFS)
    assert set(r) == set(lines)                                       # one row per page (134 today), none twice
    for i in ['bk_b06_0', 'bk_b06_1', 'bk_b06_2', 'bk_b06_3']:
        assert r[i][6] == briefs[i]['shows'].replace('|', '\\|') and r[i][7] == briefs[i]['not'] and r[i][10] == 'to draw', r[i]
    assert r['bk_b06_3'][2] == 'baba ber. *(unsure)*' and r['bk_b06_0'][5] == '✓' and r['bk_b06_2'][5] == '–'
    assert r['bk_b01_0'][10] == 'reuse' and 'pics/own/fam_mother.svg' in r['bk_b01_0'][8]   # “mama”: the word picture
    assert 'no brief yet' in r['bk_b03_0'][8] and 'no brief yet' not in r['bk_b06_0'][8]
    # the booklets in course order (PATH), in blocks of four
    order = page.evaluate("() => PATH.filter(u => u.kind === 'BK').map(u => u.book.id)")
    assert re.findall(r'^### Booklet \d+: (b\d+) ', md, re.M) == order
    assert re.findall(r'^## Block (\d+): booklets (\d+)–(\d+)', md, re.M)[:2] == [('1', '1', '4'), ('2', '5', '8')]
    assert f'- Pages: {len(lines)}' in md and f'- Briefs written: {len(briefs)}' in md and '- Delivered: 0' in md


def test_a_delivered_page_picture(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect x="8" y="8" width="80" height="80" fill="#e8a33d"/></svg>'
    (root / 'pics/own/bk_b06_2.svg').write_text(svg)
    build(root)
    v = hashlib.sha1(svg.encode()).hexdigest()[:8]
    r = rows(run(root, root / 'index.html', tmp_path / 'LIST.md'))
    assert r['bk_b06_2'][10] == 'delivered' and r['bk_b06_2'][5] == '–'   # the task column: without the own picture
    assert r['bk_b06_0'][10] == 'to draw'
    c, pg = open_page(browser, (root / 'index.html').as_uri())
    got = pg.evaluate("""async()=>{ctx={av:'🦁'};mkP('en','A');const u=PATH.find(u=>u.id==='B_bk_b06');
      const q=bookSession(u), e=q.find(e=>e.t==='pick'&&e.it.id==='bk_b06_2'), src=()=>[...document.querySelectorAll('#exb img.emo')].map(i=>i.getAttribute('src'));
      startSession(u,[e]);await wait(300);const task=src();
      startSession(u,[{t:'book',u}]);await wait(300);
      return {task, book:src(), loaded:[...document.querySelectorAll('#exb img.emo')].every(i=>i.complete&&i.naturalWidth>0)}}""")
    own = 'pics/own/bk_b06_2.svg?v=' + v
    assert own in got['task'], got                                    # the line got its picture task back (bookPicks, OWN)
    assert own in got['book'] and got['book'].count(own) == 1 and got['loaded'], got
    assert pg.errors == [], pg.errors
    c.close()


def test_the_warnings():
    # a helper corrected a line after its brief was written, a brief for a page that is gone, a page without a brief
    ln = lambda i, luo, sure=True: {'id': i, 'luo': luo, 'en': 'x', 'pic': '🏠', 'sure': sure, 'task': False, 'own': False}
    data = {'words': [{'id': 'home_house', 'luo': 'ot', 'pic': '🏠'}],
            'books': [{'n': 1, 'idx': 4, 'uid': 'B_bk_b99', 'id': 'b99', 'luo': 'ot', 'en': 'House',
                       'lines': [ln('bk_b99_0', 'ot.'), ln('bk_b99_1', 'ma en ot.'), ln('bk_b99_2', 'kom tin.', False)]}]}
    briefs = {'bk_b99_1': {'line': 'ma en kom.', 'shows': 'a house', 'not': '', 'note': ''},
              'bk_b88_0': {'line': 'kom.', 'shows': 'a chair', 'not': '', 'note': ''}}
    md = make(data, briefs, 'commit `abc`', '2026-12-10')
    r = rows(md)
    assert r['bk_b99_0'][10] == 'reuse' and 'pics/own/home_house.svg' in r['bk_b99_0'][8]
    assert 'check the brief' in r['bk_b99_1'][8] and r['bk_b99_1'][10] == 'to draw'
    assert 'no brief yet' in r['bk_b99_2'][8] and r['bk_b99_2'][2] == 'kom tin. *(unsure)*'
    top = md.split('## Block')[0]
    assert '`bk_b99_1`: the line is now `ma en ot.`' in top and '`bk_b88_0`: there is a brief but no such page' in top
    assert 'booklet 1 (b99): `bk_b99_2`' in top and '- Briefs written: 1' in top
