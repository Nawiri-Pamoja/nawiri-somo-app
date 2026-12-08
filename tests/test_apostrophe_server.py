"""#231: the check on the server turns the typographic apostrophe (’ ‘ ʼ ` ´) in helpers' Dholuo into ', like the app
   does since #226. Otherwise LG() reads ng where ng' was meant. Notes, English texts and the admin's comment stay as typed."""
import hashlib, json, os, sys, pathlib, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
os.environ['NP_NO_POLISH'] = '1'
import merge_contributions as M
from conftest import copy_repo, build, open_page
from test_review import contrib, setup, ids

LUO = {'langs': ['luo'], 'name': 'Achieng'}

def community(root):
    """The edits and new words that went live, read back from the generated src/data_community.js."""
    E, A, part = {}, [], None
    for line in (root / 'src' / 'data_community.js').read_text(encoding='utf-8').splitlines():
        if line.startswith(' edits:'): part = 'e'
        elif line.startswith(' added:'): part = 'a'
        elif line.startswith('  ') and part == 'e': k, v = line.strip().rstrip(',').split(': ', 1); E[json.loads(k)] = json.loads(v)
        elif line.startswith('  ') and part == 'a': A.append(json.loads(line.strip().rstrip(',')))
    return E, A

def test_typographic_apostrophe_becomes_apostrophe_in_queue_and_live(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo')
    contrib(root, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_cow': {'luo': 'dhiang’', 'status': 'corrected', 'note': 'we say dhiang’ here', 'at': 100}},
            added=[{'en': 'four cows', 'luo': 'dhiang‘ angʼwen', 'at': 100}])
    build(root)
    q = {i['q']: i for i in json.loads((root / 'review' / 'queue.json').read_text(encoding='utf-8'))['items']}
    cow, word = q['edit:ani_cow']['opts'], q['word:four cows']['opts']
    assert [o['luo'] for o in cow] == ["dhiang'"] and cow[0]['note'] == 'we say dhiang’ here'     # the note stays as typed
    assert [o['luo'] for o in word] == ["dhiang' ang'wen"]
    # the Dholuo super-helper says yes to the edit and corrects the new word with "Correct is:" typed with ´ and `
    contrib(root, 'inbox', 'b.json', 'Achieng', 'd2', role=LUO,
            decisions=[{'c': cow[0]['c'], 'a': 'ok', 'at': 500}, {'c': word[0]['c'], 'a': 'fix', 'v': 'dhok ang´wen ma`ber', 'at': 500}])
    build(root)
    E, A = community(root)
    assert E['ani_cow'] == {'luo': "dhiang'", 'status': 'corrected', 'note': 'we say dhiang’ here'}
    assert A == [{'en': 'four cows', 'luo': "dhok ang'wen ma'ber"}]
    c, pg = open_page(browser, (root / 'index.html').as_uri())
    try:
        assert pg.evaluate("()=>[I('ani_cow').luo, I('ani_cow').chk, LG(I('ani_cow').luo)]") == ["dhiang'", 'corrected', ['dh', 'i', 'a', "ng'"]]
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_same_text_with_either_apostrophe_is_the_same_text(tmp_path):
    r = setup(tmp_path)
    # two devices send the same correction, once with ’ and once with ': both options show the same text
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_cow': {'luo': 'dhiang’', 'at': 100}})
    contrib(r, 'inbox', 'b.json', 'Otieno', 'd2', edits={'ani_cow': {'luo': "dhiang'", 'at': 200}})
    q = M.main(r, quiet=True)['queue']
    assert [(o['luo'], o['by']) for o in q[0]['opts']] == [("dhiang'", 'Helper 1'), ("dhiang'", 'Helper 2')]
    # a super-helper's live text with ' makes a later suggestion with ’ superseded (the same text), not a new option
    contrib(r, 'inbox', 'c.json', 'Achieng', 'd3', role=LUO, edits={'ani_cow': {'luo': "dhiang'", 'at': 300}})
    contrib(r, 'inbox', 'd.json', 'Mary', 'd1', edits={'ani_cow': {'luo': 'dhiangʼ', 'at': 400}})
    out = M.main(r, quiet=True)
    assert out['live'][('edit', 'ani_cow')]['val']['luo'] == "dhiang'" and out['queue'] == []

def test_notes_english_and_comments_stay_as_typed(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_cow': {'luo': "dhiang'", 'note': 'it’s `right´', 'at': 100}},
            added=[{'en': 'cow’s milk', 'luo': 'chak dhiang’', 'at': 100}])
    p = r / 'contributions' / 'inbox' / 'a.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_cow', 'lang': 'luo', 'text': 'the cow’s picture ‘looks’ odd', 'at': 101}]
    p.write_text(json.dumps(d))
    q = {i['q'].split('|')[0]: i['opts'][0] for i in M.main(r, quiet=True)['queue']}
    assert q['edit:ani_cow']['note'] == 'it’s `right´' and q['note:ani_cow']['text'] == 'the cow’s picture ‘looks’ odd'
    assert q['word:cow’s milk']['en'] == 'cow’s milk' and q['word:cow’s milk']['luo'] == "chak dhiang'"
    # the admin's comment for an issue is not Dholuo either
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', role={'langs': ['luo', 'admin'], 'name': 'Achieng'},
            decisions=[{'c': q['note:ani_cow']['c'], 'a': 'issue', 'v': 'the cow’s picture', 'at': 500}])
    assert M.read_all(r)[1][q['note:ani_cow']['c']]['v'] == 'the cow’s picture'

def test_change_ids_come_from_the_text_as_sent(tmp_path):
    """A file that is already in contributions/ keeps its change ids, so answers sent for them still match."""
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_cow': {'luo': 'dhiang’', 'at': 100}}, added=[{'en': 'four', 'luo': 'ang’wen', 'at': 100}])
    c = lambda kind, key, h: hashlib.sha1(('%s|%s|d1|100|%s' % (kind, key, h)).encode()).hexdigest()[:12]
    assert ids(M.main(r, quiet=True)['queue']) == {'edit:ani_cow': [c('edit', 'ani_cow', 'dhiang’')], 'word:four': [c('word', 'four', 'ang’wen')]}

def test_the_repo_contributions_hold_no_typographic_apostrophe():
    """Today no file in contributions/ has one in its Dholuo, so the change gives the same result for them as before."""
    cands = M.read_all()[0]
    assert all(not any(ch in (cd['val'].get('luo') or '') for ch in M.APOS) for cs in cands.values() for cd in cs.values())

@pytest.mark.xfail(strict=True, reason="#226: the app's apos() is not on main yet; remove this mark with #226")
def test_the_app_and_the_check_change_the_same_characters(page):
    changed = page.evaluate("""()=>{ const out = {}; for (let i = 0; i < 0x10000; i++) { const ch = String.fromCharCode(i);
        if (apos(ch) !== ch) out[ch] = apos(ch); } return out; }""")
    assert changed == {ch: "'" for ch in M.APOS}
    assert {ch: ch.translate(M.APOS_MAP) for ch in M.APOS} == {ch: "'" for ch in M.APOS} and len(set(M.APOS)) == 5
