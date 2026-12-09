"""Review rules of tools/merge_contributions.py: normal helpers always wait for a super-helper of that language,
   super-helpers go live directly, their answers decide, pranks never reach children. No browser needed."""
import base64, json, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
os.environ['NP_NO_POLISH'] = '1'
import merge_contributions as M

WAV = base64.b64encode(b'RIFF' + b'\0' * 200).decode()

def contrib(root, where, name, by, dev, edits=None, added=None, audio=None, decisions=None, role=None):
    d = {'app': 'nawiri-pamoja-contrib', 'v': 1, 'at': '2026-12-01T10:00:00Z', 'by': by, 'device': dev, 'consent': True,
         'edits': edits or {}, 'added': added or [], 'audio': audio or {}}
    if decisions is not None: d['decisions'] = decisions
    if role: d['role'] = role
    p = root / 'contributions' / where; p.mkdir(parents=True, exist_ok=True)
    (p / name).write_text(json.dumps(d))

def setup(tmp):
    for s in ('src', 'audio/luo', 'audio/en', 'review'): (tmp / s).mkdir(parents=True, exist_ok=True)
    return tmp

def ids(queue): return {i['q']: [o['c'] for o in i['opts']] for i in queue}

def public(rep):
    """The report without its thank-you table, the only place names may appear (#149)."""
    out, skip = [], False
    for line in rep.splitlines():
        if line.startswith('## '): skip = line.startswith('## Erokamano')
        if not skip: out.append(line)
    return '\n'.join(out)

def test_normal_helpers_wait_super_helpers_go_live(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Prankster', 'd1', edits={'ani_dog': {'luo': 'rude word', 'at': 100}},
            audio={'ani_dog|luo': {'mime': 'audio/wav', 'ts': 100, 'data': WAV}, 'ani_dog|en': {'mime': 'audio/wav', 'ts': 100, 'data': WAV}},
            added=[{'en': 'mango juice', 'luo': 'pi maembe', 'at': 100}])
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', edits={'ani_cat': {'luo': 'paka', 'status': 'corrected', 'at': 200}},
            audio={'ani_cat|luo': {'mime': 'audio/wav', 'ts': 200, 'data': WAV}}, role={'name': 'Achieng', 'langs': ['luo']})
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', edits={'ani_cow': {'luo': 'dhiang', 'at': 300}},
            audio={'ani_cat|en': {'mime': 'audio/wav', 'ts': 300, 'data': WAV}}, role={'name': 'Philipp', 'langs': ['en']})
    out = M.main(r, quiet=True)
    live = {k for k in out['live']}
    assert ('edit', 'ani_cat') in live and ('audio', 'ani_cat|luo') in live and ('audio', 'ani_cat|en') in live
    assert ('edit', 'ani_dog') not in live and ('audio', 'ani_dog|luo') not in live and ('word', 'mango juice') not in live
    assert ('edit', 'ani_cow') not in live                 # the English super-helper cannot approve Dholuo text
    q = {i['q']: i for i in out['queue']}
    assert set(q) == {'edit:ani_dog', 'edit:ani_cow', 'word:mango juice', 'audio:ani_dog|luo', 'audio:ani_dog|en'}
    assert q['audio:ani_dog|en']['lang'] == 'en' and q['edit:ani_cow']['lang'] == 'luo'
    js = (r / 'src' / 'data_community.js').read_text()
    assert 'paka' in js and 'rude word' not in js and 'pi maembe' not in js
    assert (r / 'audio' / 'luo' / 'ani_cat.wav').exists() and not (r / 'audio' / 'luo' / 'ani_dog.wav').exists()
    assert len(list((r / 'review' / 'audio').iterdir())) == 2
    assert json.loads((r / 'review' / 'queue.json').read_text())['items']

def test_decisions_of_the_right_language_decide(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_dog': {'luo': 'guok', 'at': 100}, 'ani_ant': {'luo': 'kich', 'at': 100}},
            added=[{'en': 'mango juice', 'luo': 'pi maembe', 'at': 100}],
            audio={'ani_dog|en': {'mime': 'audio/wav', 'ts': 100, 'data': WAV}})
    contrib(r, 'inbox', 'b.json', 'Otieno', 'd2', audio={'ani_dog|en': {'mime': 'audio/wav', 'ts': 150, 'data': WAV + 'AAAA'}})
    q = ids(M.main(r, quiet=True)['queue'])
    assert len(q['audio:ani_dog|en']) == 2                # two recordings: pick the better one
    dog, ant, word = q['edit:ani_dog'][0], q['edit:ani_ant'][0], q['word:mango juice'][0]
    a1, a2 = q['audio:ani_dog|en']
    # a Dholuo super-helper answers the Dholuo items, and (wrongly) also tries the English recording
    contrib(r, 'inbox', 'c.json', 'Achieng', 'd3', role={'name': 'Achieng', 'langs': ['luo']},
            decisions=[{'c': dog, 'a': 'ok', 'at': 500}, {'c': ant, 'a': 'fix', 'v': 'kich mathindo', 'at': 500},
                       {'c': word, 'a': 'no', 'at': 500}, {'c': a1, 'a': 'ok', 'at': 500}])
    # a normal helper cannot decide anything
    contrib(r, 'inbox', 'd.json', 'Nobody', 'd4', decisions=[{'c': word, 'a': 'ok', 'at': 600}])
    out = M.main(r, quiet=True)
    assert out['live'][('edit', 'ani_dog')]['val']['luo'] == 'guok'
    assert out['live'][('edit', 'ani_ant')]['val'] == {'luo': 'kich mathindo', 'status': 'corrected', 'note': ''}
    assert ('word', 'mango juice') not in out['live'] and len(out['rejected']) == 1
    assert ('audio', 'ani_dog|en') not in out['live'] and set(ids(out['queue'])) == {'audio:ani_dog|en'}
    # the English super-helper picks the second recording
    contrib(r, 'inbox', 'e.json', 'Philipp', 'd5', role={'name': 'Philipp', 'langs': ['en']},
            decisions=[{'c': a2, 'a': 'ok', 'at': 700}, {'c': a1, 'a': 'no', 'at': 700}])
    out = M.main(r, quiet=True)
    assert out['live'][('audio', 'ani_dog|en')]['c'] == a2 and out['queue'] == []
    rep = (r / 'review' / 'community-report.md').read_text()
    assert 'Rejected' in rep and 'Nobody' not in rep
    assert 'Achieng' in rep and all(n not in public(rep) for n in ('Achieng', 'Philipp', 'Mary', 'Otieno'))   # names only in the thank-you table (#149)
    assert '| `word:mango juice` | pi maembe | a super-helper |' in rep

def test_super_helper_wins_and_old_suggestions_are_superseded(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_dog': {'luo': 'gwok', 'at': 100}})
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', edits={'ani_dog': {'luo': 'guok', 'at': 200}}, role={'name': 'Achieng', 'langs': ['luo']})
    contrib(r, 'inbox', 'c.json', 'Otieno', 'd3', edits={'ani_dog': {'luo': 'guok', 'status': 'confirmed', 'at': 300}})
    out = M.main(r, quiet=True)
    assert out['live'][('edit', 'ani_dog')]['val']['luo'] == 'guok' and out['queue'] == []   # older one superseded, same text dropped
    contrib(r, 'inbox', 'd.json', 'Otieno', 'd3', edits={'ani_dog': {'luo': 'guogi', 'at': 400}})
    q = M.main(r, quiet=True)['queue']
    assert q[0]['now'] == 'guok' and q[0]['opts'][0]['luo'] == 'guogi'

def test_maintainer_uploads_and_unreviewed_folder(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'visit-2026', 'a.json', 'Mary', 'd1', edits={'ani_dog': {'luo': 'guok', 'at': 100}})       # uploaded by the maintainer
    contrib(r, 'unreviewed', 'b.json', 'Stranger', 'd2', edits={'ani_cat': {'luo': 'paka', 'at': 100}},
            role={'name': 'Fake', 'langs': ['luo', 'en']}, decisions=[])                              # a role in a file is ignored here
    out = M.main(r, quiet=True)
    assert ('edit', 'ani_dog') in out['live'] and ('edit', 'ani_cat') not in out['live'] and ids(out['queue']) .keys() == {'edit:ani_cat'}

def test_feedback_notes_wait_for_the_right_super_helper(tmp_path):
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Teacher', 'd1', edits={}, added=[])
    d = json.loads((r / 'contributions' / 'inbox' / 'a.json').read_text())
    d['notes'] = [{'id': 'ani_dog', 'lang': 'luo', 'text': 'we say guok', 'at': 100}, {'id': 'ani_cat', 'lang': 'en', 'text': 'voice too quiet', 'at': 101},
                  {'id': '', 'lang': 'other', 'text': 'the picture of the bus is strange', 'at': 102}]
    (r / 'contributions' / 'inbox' / 'a.json').write_text(json.dumps(d))
    q = {i['q'].split('|')[0]: i for i in M.main(r, quiet=True)['queue']}
    assert {k: (i['lang'], i['id']) for k, i in q.items()} == {'note:ani_dog': ('luo', 'ani_dog'), 'note:ani_cat': ('en', 'ani_cat'), 'note:-': ('any', '')}
    assert q['note:ani_cat']['opts'][0]['text'] == 'voice too quiet' and 'guok' not in (r / 'src' / 'data_community.js').read_text()
    c = {k: i['opts'][0]['c'] for k, i in q.items()}
    # the Dholuo super-helper: done with her note, tries the English one (not hers), dismisses the "other" one
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']},
            decisions=[{'c': c['note:ani_dog'], 'a': 'ok', 'at': 500}, {'c': c['note:ani_cat'], 'a': 'ok', 'at': 500}, {'c': c['note:-'], 'a': 'no', 'at': 500}])
    out = M.main(r, quiet=True)
    assert [i['q'].split('|')[0] for i in out['queue']] == ['note:ani_cat'] and out['live'] == {} and out['rejected'] == []
    rep = (r / 'review' / 'community-report.md').read_text()
    assert 'Feedback notes dealt with' in rep and 'we say guok' in rep and '| dismissed |' in rep and '| done |' in rep
    assert 'Teacher' not in rep and 'Achieng' not in public(rep)

def test_admin_notes_forwarding_and_issues(tmp_path):
    import make_issues as MI
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Teacher', 'd1')
    p = r / 'contributions' / 'inbox' / 'a.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_dog', 'lang': 'admin', 'text': 'Lesson 3 is too long for small children', 'ctx': '🐕 dog · guok · lesson “Animals”', 'unit': 'B_w3', 'ex': 'pick', 'screen': 4, 'at': 100},
                  {'id': 'ani_cat', 'lang': 'luo', 'text': 'the picture is not a cat', 'at': 101}]
    p.write_text(json.dumps(d))
    out = M.main(r, quiet=True)
    assert [(i['q'].split('|')[0], i['lang']) for i in out['queue']] == [('note:ani_cat', 'luo')]       # the admin note is not queued: it becomes an issue
    t = MI.wanted([str(p)], r); assert len(t) == 1 and t[0][0]['val']['text'].startswith('Lesson 3')
    title, body = MI.issue(*t[0]); assert title.startswith('Feedback from the app: Lesson 3') and 'Animals' in body and 'B_w3' in body and 'screen 4' in body and t[0][0]['c'] in body
    cat = out['queue'][0]['opts'][0]['c']
    # the Dholuo super-helper passes the cat note on to the admin
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']}, decisions=[{'c': cat, 'a': 'fwd', 'at': 500}])
    q = M.main(r, quiet=True)['queue']; assert [(i['lang'], i['opts'][0].get('fwd'), i['opts'][0]['by']) for i in q] == [('admin', 'the Dholuo super-helper', 'Helper 1')]
    # the admin makes an issue of it, with a comment
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']}, decisions=[{'c': cat, 'a': 'issue', 'v': 'Picture shows a tiger?', 'at': 600}])
    assert M.main(r, quiet=True)['queue'] == []
    t = MI.wanted([str(r / 'contributions' / 'inbox' / 'c.json')], r); assert len(t) == 1
    title, body = MI.issue(*t[0]); assert 'the picture is not a cat' in body and '**Admin:** Picture shows a tiger?' in body and 'passed on' in body
    assert all(n not in title + body for n in ('Philipp', 'Achieng', 'Teacher')) and '- From: Helper 1 (' in body     # roles and pseudonyms only (#149)
    assert MI.wanted([str(r / 'contributions' / 'inbox' / 'b.json')], r) == []        # a normal forward makes no issue
    rep = (r / 'review' / 'community-report.md').read_text()
    assert '| → GitHub issue |' in rep and 'GitHub issue → GitHub issue' not in rep and all(n not in public(rep) for n in ('Philipp', 'Achieng', 'Teacher'))

def test_what_became_of_notes_is_published_without_texts(tmp_path):
    """Issue #79: review/queue.json "done" = {c: done|seen} – from super-helpers' decisions and closed GitHub issues."""
    import make_issues as MI
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Teacher', 'd1')
    p = r / 'contributions' / 'inbox' / 'a.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_dog', 'lang': 'luo', 'text': 'we say guok', 'at': 100}, {'id': 'ani_cat', 'lang': 'en', 'text': 'voice too quiet', 'at': 101},
                  {'id': 'ani_cow', 'lang': 'luo', 'text': 'not about Dholuo', 'at': 102}, {'id': '', 'lang': 'admin', 'text': 'more stories please', 'at': 103},
                  {'id': 'ani_ant', 'lang': 'luo', 'text': 'still waiting', 'at': 104}]
    p.write_text(json.dumps(d))
    out = M.main(r, quiet=True)
    c = {i['id']: i['opts'][0]['c'] for i in out['queue']}
    adm = MI.wanted([str(p)], r)[0][0]['c']
    assert out['done'] == {}
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']},
            decisions=[{'c': c['ani_dog'], 'a': 'ok', 'at': 500}, {'c': c['ani_cow'], 'a': 'fwd', 'at': 500}])
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']},
            decisions=[{'c': c['ani_cat'], 'a': 'no', 'at': 600}])
    # forwarded (↪) is not finished; the admin's note is an issue that is still open
    q = json.loads((M.main(r, quiet=True), (r / 'review' / 'queue.json').read_text())[1])
    assert q['done'] == {c['ani_dog']: 'done', c['ani_cat']: 'seen'}
    # the admin makes an issue of the forwarded note; both issues are closed (fake gh output, no network)
    contrib(r, 'inbox', 'e.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']}, decisions=[{'c': c['ani_cow'], 'a': 'issue', 'v': '', 'at': 700}])
    body = lambda cd: MI.issue(cd, '', '')[1]
    notes = {cd['c']: cd for (k, _), cs in M.read_all(r)[0].items() if k == 'note' for cd in cs.values()}
    fake = json.dumps([{'body': body(notes[adm]), 'stateReason': 'NOT_PLANNED'}, {'body': body(notes[c['ani_cow']]), 'stateReason': 'COMPLETED'},
                       {'body': 'Somo note 0123456789ab · written by hand, no label check here', 'stateReason': 'COMPLETED'}, {'body': 'no id'}, 'junk'])
    calls = []
    class R: returncode, stdout = 0, fake
    got = MI.closed(lambda *a: calls.append(a) or R())
    assert got == {adm: 'seen', c['ani_cow']: 'done', '0123456789ab': 'done'}
    assert '--label' in calls[0] and 'feedback' in calls[0] and 'closed' in calls[0]
    class Fail: returncode, stdout = 1, ''
    assert MI.closed(lambda *a: Fail()) == {} and MI.parse_closed('not json') == {}
    (r / '.cache').mkdir(); (r / '.cache' / 'closed-notes.json').write_text(json.dumps(got))
    M.main(r, quiet=True)
    raw = (r / 'review' / 'queue.json').read_text(); q = json.loads(raw)
    assert q['done'] == {c['ani_dog']: 'done', c['ani_cat']: 'seen', c['ani_cow']: 'done', adm: 'seen'}     # not the stray id, not ani_ant
    assert [i['id'] for i in q['items']] == ['ani_ant']
    assert all(t not in json.dumps(q['done']) for t in ('guok', 'quiet', 'stories', 'Teacher'))

def test_own_note_of_a_super_helper_is_seen(tmp_path):
    """Issue #79: a super-helper's note in her own language goes to nobody else, so it shows 👀 Seen, never ⏳ for ever."""
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']})
    p = r / 'contributions' / 'inbox' / 'a.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_dog', 'lang': 'luo', 'text': 'check guok', 'at': 100}, {'id': 'ani_cat', 'lang': 'en', 'text': 'voice', 'at': 101}]
    p.write_text(json.dumps(d))
    out = M.main(r, quiet=True)
    assert list(out['done'].values()) == ['seen']                       # her Dholuo note
    assert [i['id'] for i in out['queue'] if i['kind'] == 'note'] == ['ani_cat']   # the English one waits for the English super-helper


def test_not_ok_to_the_admin_for_edits_words_and_recordings(tmp_path):
    """Issue #148: 🚩 from the Dholuo super-helper → never live, out of the Dholuo list, in the admin's list. The admin
    can only remove it (no); an admin's ok or fix is ignored. A forwarded note behaves as before."""
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Prankster', 'd1', edits={'ani_dog': {'luo': 'rude word', 'at': 100}},
            added=[{'en': 'mango juice', 'luo': 'a joke', 'at': 100}], audio={'ani_dog|luo': {'mime': 'audio/wav', 'ts': 100, 'data': WAV}})
    p = r / 'contributions' / 'inbox' / 'a.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_cat', 'lang': 'luo', 'text': 'a rude note', 'at': 101}]; p.write_text(json.dumps(d))
    q = ids(M.main(r, quiet=True)['queue'])
    edit, word, rec, note = q['edit:ani_dog'][0], q['word:mango juice'][0], q['audio:ani_dog|luo'][0], [v for k, v in q.items() if k.startswith('note:')][0][0]
    fwd = [{'c': c, 'a': 'fwd', 'at': 500} for c in (edit, word, rec, note)]
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']}, decisions=fwd)
    out = M.main(r, quiet=True)
    assert out['live'] == {} and out['rejected'] == []
    assert sorted((i['q'].split('|')[0] if i['kind'] == 'note' else i['q'], i['lang'], i['opts'][0].get('fwd')) for i in out['queue']) == [
        ('audio:ani_dog|luo', 'admin', 'the Dholuo super-helper'), ('edit:ani_dog', 'admin', 'the Dholuo super-helper'),
        ('note:ani_cat', 'admin', 'the Dholuo super-helper'), ('word:mango juice', 'admin', 'the Dholuo super-helper')]
    assert len(list((r / 'review' / 'audio').iterdir())) == 1          # the admin can still listen to it
    assert 'rude word' not in (r / 'src' / 'data_community.js').read_text() and not (r / 'audio' / 'luo' / 'ani_dog.wav').exists()
    # the admin (en + admin) tries to approve and correct: ignored, still waiting for the admin, not live
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']},
            decisions=[{'c': edit, 'a': 'ok', 'at': 600}, {'c': word, 'a': 'fix', 'v': 'pi maembe', 'at': 600}, {'c': rec, 'a': 'ok', 'at': 600}])
    out = M.main(r, quiet=True)
    assert out['live'] == {} and out['rejected'] == []
    assert sorted(i['q'] for i in out['queue'] if i['lang'] == 'admin' and i['kind'] != 'note') == ['audio:ani_dog|luo', 'edit:ani_dog', 'word:mango juice']
    # the admin removes them (a later answer wins)
    contrib(r, 'inbox', 'e.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']},
            decisions=[{'c': c, 'a': 'no', 'at': 700} for c in (edit, word, rec)])
    out = M.main(r, quiet=True)
    assert out['live'] == {} and sorted(cd['c'] for cd, _ in out['rejected']) == sorted([edit, word, rec])
    assert {who for _, who in out['rejected']} == {'the admin'}
    assert [i['kind'] for i in out['queue']] == ['note'] and not list((r / 'review' / 'audio').iterdir())

def test_admin_cannot_remove_what_was_not_passed_on(tmp_path):
    """Issue #148: an admin's ✗ only counts for a forwarded suggestion; the Dholuo super-helper can still decide later."""
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Mary', 'd1', edits={'ani_dog': {'luo': 'guok', 'at': 100}})
    dog = ids(M.main(r, quiet=True)['queue'])['edit:ani_dog'][0]
    contrib(r, 'inbox', 'b.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']}, decisions=[{'c': dog, 'a': 'no', 'at': 500}])
    out = M.main(r, quiet=True)
    assert [(i['q'], i['lang']) for i in out['queue']] == [('edit:ani_dog', 'luo')] and out['rejected'] == []
    # a 🚩 by mistake, then ✓ after sending: the newer answer of the Dholuo super-helper wins
    contrib(r, 'inbox', 'c.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']}, decisions=[{'c': dog, 'a': 'fwd', 'at': 400}])
    contrib(r, 'inbox', 'e.json', 'Achieng', 'd2', role={'name': 'Achieng', 'langs': ['luo']}, decisions=[{'c': dog, 'a': 'ok', 'at': 900}])
    out = M.main(r, quiet=True)
    assert ('edit', 'ani_dog') in out['live'] and out['queue'] == [] and out['rejected'] == []

def test_no_names_in_public_only_helper_numbers_and_roles(tmp_path):
    """Issue #149: queue.json, the report (outside "Erokamano") and feedback issues never name anyone. A normal helper is
    "Helper N", one number per device by first appearance (stable when newer files come); super-helpers are roles."""
    import make_issues as MI
    r = setup(tmp_path)
    note = lambda p, n: (p.write_text(json.dumps(dict(json.loads(p.read_text()), notes=n))))
    inbox = r / 'contributions' / 'inbox'
    contrib(r, 'inbox', '2026-12-01-d1-aaaa.json', 'Kid Tester', 'd1', edits={'ani_dog': {'luo': 'guok silly', 'at': 100}})
    contrib(r, 'inbox', '2026-12-02-d2-bbbb.json', 'Mary Atieno', 'd2', edits={'ani_cat': {'luo': 'paka', 'note': 'we say paka', 'at': 200}})
    contrib(r, 'inbox', '2026-12-03-d1-cccc.json', 'Kid Tester', 'd1', audio={'ani_cat|luo': {'mime': 'audio/wav', 'ts': 300, 'data': WAV}})
    note(inbox / '2026-12-03-d1-cccc.json', [{'id': 'ani_cow', 'lang': 'admin', 'text': 'more cows please', 'at': 301},
                                              {'id': 'ani_ant', 'lang': 'luo', 'text': 'kich is right', 'at': 302}])
    contrib(r, 'inbox', '2026-12-04-x.json', 'No Device', '')                       # no device id: its own device
    note(inbox / '2026-12-04-x.json', [{'id': 'ani_ant', 'lang': 'en', 'text': 'voice?', 'at': 400}])
    contrib(r, 'visit-2026', 'a.json', 'Field Team', 'd9', edits={'ani_cow': {'luo': 'dhiang', 'at': 50}})   # maintainer upload
    out = M.main(r, quiet=True)
    by = {i['q']: [o['by'] for o in i['opts']] for i in out['queue'] if i['kind'] != 'note'}
    assert by == {'edit:ani_dog': ['Helper 1'], 'edit:ani_cat': ['Helper 2'], 'audio:ani_cat|luo': ['Helper 1']}   # two sends of d1: the same number
    assert sorted(o['by'] for i in out['queue'] if i['kind'] == 'note' for o in i['opts']) == ['Helper 1', 'Helper 3']
    # the Dholuo super-helper rejects the silly edit, passes the cat edit on and checks an entry herself
    contrib(r, 'inbox', '2026-12-05-d5-dddd.json', 'Achieng Super', 'd5', role={'name': 'Achieng Super', 'langs': ['luo']},
            decisions=[{'c': ids(out['queue'])['edit:ani_dog'][0], 'a': 'no', 'at': 500}, {'c': ids(out['queue'])['edit:ani_cat'][0], 'a': 'fwd', 'at': 500}],
            edits={'ani_ant': {'luo': 'kich', 'note': 'checked', 'at': 500}})
    contrib(r, 'inbox', '2026-12-06-d6-eeee.json', 'Otieno Second', 'd6', edits={'ani_bee': {'luo': 'kich?', 'at': 600}})   # a new device
    out = M.main(r, quiet=True)
    by = {i['q']: (i['opts'][0]['by'], i['opts'][0].get('fwd')) for i in out['queue'] if i['kind'] != 'note'}
    assert by['edit:ani_cat'] == ('Helper 2', 'the Dholuo super-helper') and by['edit:ani_bee'] == ('Helper 4', None)
    assert by['audio:ani_cat|luo'] == ('Helper 1', None)                             # numbers unchanged by newer files
    names = ('Kid Tester', 'Mary Atieno', 'No Device', 'Field Team', 'Achieng Super', 'Otieno Second', 'Kid', 'Mary', 'Achieng', 'Otieno')
    raw = (r / 'review' / 'queue.json').read_text()
    assert all(n not in raw for n in names)
    rep = (r / 'review' / 'community-report.md').read_text()
    assert all(n not in public(rep) for n in names) and 'Achieng Super' in rep and 'Field Team' in rep   # thank-you list kept
    assert '| `edit:ani_dog` | guok silly | a super-helper |' in rep and '| `ani_ant` | kich | checked | a super-helper |' in rep
    # feedback issues: "From: Helper N" for a normal helper, "From: a super-helper" for a file with a role
    t = MI.wanted([str(inbox / '2026-12-03-d1-cccc.json')], r); assert len(t) == 1
    title, body = MI.issue(*t[0]); assert '- From: Helper 1 (' in body and all(n not in title + body for n in names)
    contrib(r, 'inbox', '2026-12-07-d5-ffff.json', 'Achieng Super', 'd5', role={'name': 'Achieng Super', 'langs': ['luo']})
    note(inbox / '2026-12-07-d5-ffff.json', [{'id': '', 'lang': 'admin', 'text': 'a bigger button', 'at': 700}])
    title, body = MI.issue(*MI.wanted([str(inbox / '2026-12-07-d5-ffff.json')], r)[0]); assert '- From: a super-helper (' in body and 'Achieng' not in title + body
    contrib(r, 'visit-2026', 'b.json', 'Field Team', 'd9')
    note(r / 'contributions' / 'visit-2026' / 'b.json', [{'id': '', 'lang': 'admin', 'text': 'from the visit', 'at': 800}])
    title, body = MI.issue(*MI.wanted([str(r / 'contributions' / 'visit-2026' / 'b.json')], r)[0]); assert '- From: Nawiri Pamoja (' in body

def test_admin_makes_an_issue_of_a_passed_on_edit_word_or_recording(tmp_path, capsys):
    """Issue #166: an admin's 🐙 (issue) on a passed-on edit, word or recording counts like the admin's ✗: removed, never
    live. make_issues.py makes one issue per entry, label "passed-on" (not "feedback"), no names, never twice."""
    import make_issues as MI, shutil
    r = setup(tmp_path)
    for f in ('data_words.js', 'data_talk.js', 'data_ins.js'): shutil.copy(pathlib.Path(M.ROOT) / 'src' / f, r / 'src' / f)   # English of an entry id
    contrib(r, 'inbox', '2026-12-01-d1-aaaa.json', 'Kid Tester', 'd1', edits={'ani_dog': {'luo': 'rude word', 'at': 100}},
            added=[{'en': 'mango juice', 'luo': 'a joke', 'at': 100}], audio={'ani_cow|luo': {'mime': 'audio/wav', 'ts': 100, 'data': WAV}})
    contrib(r, 'inbox', '2026-12-02-d2-bbbb.json', 'Mary Atieno', 'd2', edits={'ani_dog': {'luo': 'guok?', 'at': 200}}, audio={'ani_cat|luo': {'mime': 'audio/wav', 'ts': 200, 'data': WAV}})
    p = r / 'contributions' / 'inbox' / '2026-12-02-d2-bbbb.json'; d = json.loads(p.read_text())
    d['notes'] = [{'id': 'ani_ant', 'lang': 'luo', 'text': 'a note', 'at': 201}]; p.write_text(json.dumps(d))
    q = ids(M.main(r, quiet=True)['queue'])
    dog, word, cow, cat, note = q['edit:ani_dog'], q['word:mango juice'], q['audio:ani_cow|luo'], q['audio:ani_cat|luo'], [v for k, v in q.items() if k.startswith('note:')][0]
    assert len(dog) == 2
    sh = {'name': 'Achieng Super', 'langs': ['luo']}; adm = {'name': 'Philipp Admin', 'langs': ['en', 'admin']}
    contrib(r, 'inbox', '2026-12-03-d5-cccc.json', 'Achieng Super', 'd5', role=sh, decisions=[{'c': c, 'a': 'fwd', 'at': 500} for c in dog + word + cow + note])
    # the admin answers 🐙 on everything passed on, and on a recording that was never passed on (ignored: no right to decide it)
    dec = [{'c': c, 'a': 'issue', 'v': 'The app saved an empty text? @someone', 'at': 1765200000000} for c in dog + word] + \
          [{'c': c, 'a': 'issue', 'v': '', 'at': 1765200000000} for c in cow + cat]
    contrib(r, 'inbox', '2026-12-08-d3-dddd.json', 'Philipp Admin', 'd3', role=adm, decisions=dec)
    out = M.main(r, quiet=True)
    assert out['live'] == {} and sorted(cd['c'] for cd, _ in out['rejected']) == sorted(dog + word + cow)
    assert {who for _, who in out['rejected']} == {'the admin (→ GitHub issue)'}
    assert sorted((i['q'].split('|')[0] if i['kind'] == 'note' else i['q'], i['lang']) for i in out['queue']) == [('audio:ani_cat|luo', 'luo'), ('note:ani_ant', 'admin')]
    assert 'rude word' not in (r / 'src' / 'data_community.js').read_text() and not (r / 'audio' / 'luo' / 'ani_cow.wav').exists()
    assert '| the admin (→ GitHub issue) |' in (r / 'review' / 'community-report.md').read_text()
    # the issues: one per entry, not for the recording that was never passed on, not for the note (no 🐙 for it)
    f = str(r / 'contributions' / 'inbox' / '2026-12-08-d3-dddd.json')
    made = MI.main(['--dry-run', f, f], r)                                         # the same file twice: still once each
    assert [t for t, _, _ in made] == ['Passed on as not OK: recording ani_cow (Dholuo)', 'Passed on as not OK: correction ani_dog',
                                       'Passed on as not OK: new word mango juice'] and {l for _, _, l in made} == {'passed-on'}
    rec, edit, new = [b for _, b, _ in made]
    assert '- Entry: `ani_cow` · English: `cow`' in rec and 'a recording (not attached; it stays in the public `contributions/inbox/2026-12-01-d1-aaaa.json` file)' in rec
    assert '**Admin:** (no comment)' in rec and '- Passed on by: the Dholuo super-helper' in rec and 'from Helper 1, ' in rec
    assert 'Dholuo `rude word` · from Helper 1' in edit and 'Dholuo `guok?` · from Helper 2' in edit and '- Entry: `ani_dog` · English: `dog`' in edit
    assert '**Admin:** The app saved an empty text? @someone' in edit and '- Answered by the admin: 2025-12-08' in edit
    assert 'Dholuo `a joke`' in new and 'English: `mango juice`' in new
    names = ('Kid Tester', 'Mary Atieno', 'Achieng', 'Philipp', 'Kid', 'Mary')
    assert all(n not in t + b for t, b, _ in made for n in names)
    assert all(not MI.NOTE_ID.findall(b) for _, b, _ in made)                                     # not read as a note (#79)
    assert MI.parse_closed(json.dumps([{'body': b, 'stateReason': 'COMPLETED'} for _, b, _ in made])) == {}
    assert ('Somo passed-on %s ·' % dog[0]) in edit                                                # the oldest suggestion's id: looked up before making it
    assert MI.wanted([f], r) == []                                                                  # no note issue from these answers
    assert MI.main(['--dry-run', str(r / 'contributions' / 'inbox' / '2026-12-03-d5-cccc.json')], r) == []   # a 🚩 alone makes none
    # a newer answer of the Dholuo super-helper wins: then no issue is made from the admin's file
    contrib(r, 'inbox', '2026-12-09-d5-eeee.json', 'Achieng Super', 'd5', role=sh, decisions=[{'c': c, 'a': 'ok', 'at': 1765300000000} for c in word])
    out = M.main(r, quiet=True)
    assert list(out['live']) == [('word', 'mango juice')]
    assert [t for t, _, _ in MI.main(['--dry-run', f], r)] == ['Passed on as not OK: recording ani_cow (Dholuo)', 'Passed on as not OK: correction ani_dog']
    capsys.readouterr()

def test_a_passed_on_issue_keeps_helper_text_inside_code_marks(tmp_path):
    """Review of #166: the English of a new word is typed by any helper. It stood in the issue's footer and title as plain
    markdown, where it can mention an account, embed a picture or link the issue into another one."""
    import make_issues as MI, re
    r = setup(tmp_path)
    bad = '@Octocat ![x](http://e.x/a.png) </sub> #1'
    contrib(r, 'inbox', '2026-12-01-d1-aaaa.json', 'Kid Tester', 'd1', added=[{'en': bad, 'luo': 'see [here](http://e.x) @Octocat #2', 'at': 100}])
    word = [i['opts'][0]['c'] for i in M.main(r, quiet=True)['queue'] if i['kind'] == 'word']
    contrib(r, 'inbox', '2026-12-03-d5-cccc.json', 'Achieng Super', 'd5', role={'name': 'Achieng Super', 'langs': ['luo']}, decisions=[{'c': c, 'a': 'fwd', 'at': 500} for c in word])
    contrib(r, 'inbox', '2026-12-08-d3-dddd.json', 'Philipp Admin', 'd3', role={'name': 'Philipp Admin', 'langs': ['en', 'admin']}, decisions=[{'c': c, 'a': 'issue', 'v': '', 'at': 1765200000000} for c in word])
    M.main(r, quiet=True)
    (title, body, label), = MI.main(['--dry-run', str(r / 'contributions' / 'inbox' / '2026-12-08-d3-dddd.json')], r)
    assert title == 'Passed on as not OK: new word Octocat x http e x a png sub 1' and label == 'passed-on'
    outside = re.sub(r'`[^`]*`', '', body)                                # what GitHub reads as markdown
    assert not re.search(r'octocat|e\.x|</sub> #|#[12]\b|!\[', outside, re.I), outside
    assert 'English: `%s`' % bad in body and 'Dholuo `see [here](http://e.x) @Octocat #2`' in body   # still there to read, as code
    assert body.rstrip().endswith('<sub>Somo passed-on %s · word · answer here; the helper does not see GitHub.</sub>' % word[0])


def test_issue_maker_does_not_make_the_same_issue_twice(tmp_path):
    """Issue #166: with gh, an issue whose id is already in a body is not made again; the label is "passed-on"."""
    import make_issues as MI
    r = setup(tmp_path)
    contrib(r, 'inbox', 'a.json', 'Kid', 'd1', edits={'ani_dog': {'luo': 'rude word', 'at': 100}})
    dog = ids(M.main(r, quiet=True)['queue'])['edit:ani_dog']
    contrib(r, 'inbox', 'b.json', 'Achieng', 'd5', role={'name': 'Achieng', 'langs': ['luo']}, decisions=[{'c': dog[0], 'a': 'fwd', 'at': 500}])
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']}, decisions=[{'c': dog[0], 'a': 'issue', 'v': 'x', 'at': 600}])
    f = str(r / 'contributions' / 'inbox' / 'c.json')
    calls, exists = [], []
    class R:
        def __init__(s, out=''): s.returncode, s.stdout, s.stderr = 0, out, ''
    def fake(*a):
        calls.append(a)
        return R(str(len(exists))) if a[:2] == ('issue', 'list') else (exists.append(1), R('https://github.com/x/1'))[1] if a[:2] == ('issue', 'create') else R()
    old = MI.gh; MI.gh = fake
    try:
        assert len(MI.main([f], r)) == 1 and MI.main([f], r) == []
    finally: MI.gh = old
    create = [a for a in calls if a[:2] == ('issue', 'create')]
    assert len(create) == 1 and create[0][-2:] == ('--label', 'passed-on') and 'feedback' not in create[0]
    assert ('label', 'create', 'passed-on') == calls[0][:3] and not any(a[:3] == ('label', 'create', 'feedback') for a in calls)
    assert any(a[:2] == ('issue', 'list') and '"Somo passed-on %s" in:body' % dog[0] in a for a in calls)
