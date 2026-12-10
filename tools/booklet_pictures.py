#!/usr/bin/env python3
"""The list of booklet pictures for the illustrator (#276): one picture per booklet page, in course order.

    python3 build.py
    python3 tools/booklet_pictures.py          # writes design/booklets/LIST.md

The facts come from the built app itself (index.html, loaded in the tests' browser, Playwright), so the list never
disagrees with what a child sees: the booklets in PATH order, every line with helpers' corrections (luoOf), its English,
today's picture, whether it is unsure, whether it gets a picture task before the booklet without an own picture
(bookPicks() with OWN[id] removed for that call), whether pics/own/<page id>.svg exists (OWN, delivered) and, for a
one-word line, whether the word's own picture exists (a page can only copy a word picture that is drawn).
Only the human brief (must show / must not show / note) is written by hand: design/booklets/briefs.tsv, keyed by page id.
Whoever changes briefs.tsv runs this script in the same pull request. build.py and the workflows never touch LIST.md.
"""
import argparse, datetime, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from review_shot import launch                     # the same browser as the tests and the review photos

BLOCK = 4                                          # booklets per block: one block = one paid piece of work
COLS = ['id', 'line', 'shows', 'not', 'note']

READ = r"""() => {
  const bks = PATH.filter(u => u.kind === 'BK');
  // #245: does the line get a picture task today without an own picture? bookPicks() with OWN[id] removed for that call
  const task = (its, it) => { const had = Object.prototype.hasOwnProperty.call(OWN, it.id), v = OWN[it.id];
    if (had) delete OWN[it.id];
    try { return bookPicks(its).some(e => e.it === it); } finally { if (had) OWN[it.id] = v; } };
  const words = KIND.w.filter(x => luoOf(x)).map(x => ({id: x.id, luo: luoOf(x), pic: x.pic, own: !!OWN[x.id]}));   // own: the word picture is drawn (#75)
  return {words, books: bks.map((u, n) => { const its = u.ids.map(I).filter(Boolean);
    return {n: n + 1, idx: u.idx, uid: u.id, id: u.book.id, luo: u.book.luo, en: u.book.en,
      lines: its.map(it => ({id: it.id, luo: luoOf(it), en: it.en, pic: it.pic, sure: !!it.sure, task: task(its, it), own: !!OWN[it.id]}))}; })};
}"""


def read_briefs(path):
    """briefs.tsv → {id: {line, shows, not, note}}, in file order. Raises ValueError on a broken file."""
    rows = {}
    lines = pathlib.Path(path).read_text(encoding='utf-8-sig').splitlines()     # utf-8-sig: an editor's byte-order mark is no error
    if not lines or lines[0].split('\t') != COLS: raise ValueError(f'{path}: the first line must be: ' + '<tab>'.join(COLS))
    for k, l in enumerate(lines[1:], 2):
        if not l.strip(): continue
        f = l.split('\t')
        if 3 <= len(f) < len(COLS): f += [''] * (len(COLS) - len(f))        # an editor removed the tabs of empty last fields
        if len(f) != len(COLS): raise ValueError(f'{path} line {k}: {len(f)} fields, not {len(COLS)} (fields are separated by tabs)')
        f = [x.strip() for x in f]
        if not f[0] or not f[1] or not f[2]: raise ValueError(f'{path} line {k}: id, line and shows must not be empty')
        if f[0] in rows: raise ValueError(f'{path} line {k}: {f[0]} has a brief already')
        rows[f[0]] = dict(zip(COLS[1:], f[1:]))
    return rows


def read_app(app):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = launch(p)
        c = b.new_context()
        pg = c.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(pathlib.Path(app).resolve().as_uri()); pg.wait_for_timeout(500)
        data = pg.evaluate(READ)
        c.close(); b.close()
    if errs: raise RuntimeError('the app reported errors: ' + '; '.join(errs))
    return data


def git(*a):
    try: return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: return ''


def made_from():
    sha = git('rev-parse', '--short', 'HEAD')
    if not sha: return 'an unknown commit'
    dirty = git('status', '--porcelain', '--', 'src', ':!src/data_community.js', 'pics/own')   # data_community.js: rewritten by every build
    return f'commit `{sha}`' + (' with changes not committed yet' if dirty else '')


def cell(s):
    return str(s).replace('\\', '\\\\').replace('|', '\\|').replace('\n', ' ').strip()


def current(ln):
    """the line as it would stand in the data file: unsure lines end with '?' (as in briefs.tsv)"""
    return ln['luo'] + ('' if ln['sure'] else '?')


def reuse_of(ln, words):
    """a one-word line: the whole line (without its final '.') is exactly the Dholuo of a word → that word's id"""
    t = ln['luo'].strip()
    t = t[:-1] if t.endswith('.') else t
    same = [w for w in words if w['luo'] == t]
    if not same: return None
    np = lambda s: ''.join(ch for ch in s if ch != '\ufe0f' and not (0x1F3FB <= ord(ch) <= 0x1F3FF))
    same.sort(key=lambda w: np(w['pic']) != np(ln['pic']))          # a word with the page's own picture first
    return same[0]


def make(data, briefs, made, date):
    books, words = data['books'], data['words']
    ids = {ln['id'] for bk in books for ln in bk['lines']}
    rows, nobrief, changed = {}, [], []
    wait = lambda r: r[2] == 'reuse' and not r[1].get('own')          # a one-word page whose word picture is not drawn yet
    for bk in books:
        for ln in bk['lines']:
            br, ru = briefs.get(ln['id']), reuse_of(ln, words)
            warn = []
            status = 'delivered' if ln['own'] else 'reuse' if ru else 'to draw'
            if not br and not ru and not ln['own']: warn.append('no brief yet'); nobrief.append((bk, ln['id']))
            if br and br['line'] != current(ln):
                warn.append(f"check the brief: it was written for `{cell(br['line'])}`"); changed.append((ln['id'], br['line'], current(ln)))
            rows[ln['id']] = (br, ru, status, warn)
    gone = [i for i in briefs if i not in ids]
    pages = len(ids); delivered = sum(1 for r in rows.values() if r[2] == 'delivered')
    notask = sum(1 for bk in books for ln in bk['lines'] if not ln['task'])
    waiting = len({r[1]['id'] for r in rows.values() if wait(r)})
    o = []
    o += ['# Booklet pictures: the list for the illustrator (#276)', '',
          'One picture for every page of the reading booklets, in the order children meet them in the course. Each row is one '
          'page: its Dholuo line, the English, the emoji it shows today and what the new picture must show and must not show '
          '(so it fits no other line of the same booklet). Draw each picture as an **SVG file, square, one file per page**, '
          'named `pics/own/<page id>.svg` (for example `pics/own/bk_b06_0.svg`). The app shows it at about 46 px on the booklet '
          'page and about 74 px in the picture task before the booklet (measured on phones and tablets), so: few, large shapes '
          'and a plain background. '
          'A delivered file replaces the emoji with no change to the app, and the line then gets its picture task.', '',
          f'Made on {date} with `python3 tools/booklet_pictures.py`, from {made}: the facts come from the built app, the briefs '
          'from `design/booklets/briefs.tsv`. Do not edit this file by hand: change `briefs.tsv` and run the script again.', '',
          'The tool cannot see whether a line changed **after** its picture was delivered: the design-prep agent checks the '
          'delivered pages by hand when lines change.', '',
          f'- Pages: {pages}', f'- Briefs written: {sum(1 for i in briefs if i in ids)}', f'- Delivered: {delivered}',
          f'- Without a picture task today: {notask}',
          f'- Word pictures that one-word pages wait for and that are not drawn yet: {waiting}', '',
          'Status: `delivered` = `pics/own/<page id>.svg` exists · `to draw` = still to draw · `reuse` = a one-word line: the '
          'picture of that word (#75) also serves the page, no brief needed. Where the note says the word picture is not '
          'drawn yet, draw it once as the word\'s file and copy it to the page\'s file. ✓ in “task” = the line already gets a picture task '
          'before the booklet with today\'s picture; – = it gets one only with its own picture. *(unsure)* = the Dholuo line is '
          'not confirmed yet.', '']
    o += ['## Warnings', '']
    if not (nobrief or changed or gone): o += ['None.', '']
    for i, was, now in changed:
        o.append(f'- `{i}`: the line is now `{cell(now)}`, the brief was written for `{cell(was)}`: check the brief.')
    for i in gone:
        o.append(f'- `{i}`: there is a brief but no such page (a booklet or line was removed or moved).')
    if nobrief:
        o.append(f'- No brief yet ({len(nobrief)} pages):')
        for bk in books:
            mine = [i for b, i in nobrief if b is bk]
            if mine: o.append(f"  - booklet {bk['n']} ({bk['id']}): " + ', '.join(f'`{i}`' for i in mine))
    o.append('')
    for s in range(0, len(books), BLOCK):
        part = books[s:s + BLOCK]
        todo = sum(1 for bk in part for ln in bk['lines'] if rows[ln['id']][2] == 'to draw')
        ru = sum(1 for bk in part for ln in bk['lines'] if rows[ln['id']][2] == 'reuse')
        nw = len({rows[ln['id']][1]['id'] for bk in part for ln in bk['lines'] if wait(rows[ln['id']])})
        o += [f"## Block {s // BLOCK + 1}: booklets {part[0]['n']}–{part[-1]['n']}", '',
              f'{todo} pictures to draw' + (f', {ru} to copy from a word picture' if ru else '')
              + (f' ({nw} of these word pictures {"is" if nw == 1 else "are"} not drawn yet)' if nw else '') + '.', '']
        for bk in part:
            o += [f"### Booklet {bk['n']}: {bk['id']} · {cell(bk['luo'])} ({cell(bk['en'])})", '',
                  f"Lesson {bk['idx'] + 1} of the course (`{bk['uid']}`).", '',
                  '| # | page id | Dholuo | English | today | task | must show | must not show | note | file | status |',
                  '|---|---|---|---|---|---|---|---|---|---|---|']
            for k, ln in enumerate(bk['lines']):
                br, ru, status, warn = rows[ln['id']]
                luo = cell(ln['luo']) + ('' if ln['sure'] else ' *(unsure)*')
                note = [cell(br['note'])] if br and br['note'] else []
                if ru and status == 'reuse':
                    note.append((f"copy `pics/own/{ru['id']}.svg` (word picture, #75) to `pics/own/{ln['id']}.svg`" if ru.get('own') else
                                 f"the word picture `pics/own/{ru['id']}.svg` (#75) is not drawn yet: draw it once, then copy it to `pics/own/{ln['id']}.svg`"))
                note += ['⚠ ' + w for w in warn]
                o.append('| ' + ' | '.join([str(k + 1), f"`{ln['id']}`", luo, cell(ln['en']), cell(ln['pic']), '✓' if ln['task'] else '–',
                                            cell(br['shows']) if br else '', cell(br['not']) if br else '', ' · '.join(note),
                                            f"`pics/own/{ln['id']}.svg`", status]) + ' |')
            o.append('')
    return '\n'.join(o)


def main():
    ap = argparse.ArgumentParser(description='Write the list of booklet pictures for the illustrator (#276).')
    ap.add_argument('--app', default=str(ROOT / 'index.html'), help='the built app (default ./index.html: run python3 build.py first)')
    ap.add_argument('--briefs', default=str(ROOT / 'design/booklets/briefs.tsv'))
    ap.add_argument('--out', default=str(ROOT / 'design/booklets/LIST.md'))
    ap.add_argument('--date', default=datetime.date.today().isoformat(), help='the date written into the list (default today)')
    a = ap.parse_args()
    if not pathlib.Path(a.app).exists(): sys.exit(f'{a.app} not found: run python3 build.py first')
    try: briefs = read_briefs(a.briefs)
    except ValueError as e: sys.exit(str(e))
    text = make(read_app(a.app), briefs, made_from(), a.date)
    pathlib.Path(a.out).write_text(text + '\n', encoding='utf-8')
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
