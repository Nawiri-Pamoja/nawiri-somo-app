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
    assert 'Achieng' in rep and 'Rejected' in rep and 'Nobody' not in rep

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
    assert 'Feedback notes dealt with' in rep and 'we say guok' in rep and '(dismissed)' in rep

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
    q = M.main(r, quiet=True)['queue']; assert [(i['lang'], i['opts'][0].get('fwd')) for i in q] == [('admin', 'Achieng')]
    # the admin makes an issue of it, with a comment
    contrib(r, 'inbox', 'c.json', 'Philipp', 'd3', role={'name': 'Philipp', 'langs': ['en', 'admin']}, decisions=[{'c': cat, 'a': 'issue', 'v': 'Picture shows a tiger?', 'at': 600}])
    assert M.main(r, quiet=True)['queue'] == []
    t = MI.wanted([str(r / 'contributions' / 'inbox' / 'c.json')], r); assert len(t) == 1
    title, body = MI.issue(*t[0]); assert 'the picture is not a cat' in body and 'Picture shows a tiger?' in body and 'Philipp' in body and 'passed on' in body
    assert MI.wanted([str(r / 'contributions' / 'inbox' / 'b.json')], r) == []        # a normal forward makes no issue
    assert 'GitHub issue' in (r / 'review' / 'community-report.md').read_text()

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
        ('audio:ani_dog|luo', 'admin', 'Achieng'), ('edit:ani_dog', 'admin', 'Achieng'), ('note:ani_cat', 'admin', 'Achieng'), ('word:mango juice', 'admin', 'Achieng')]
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
