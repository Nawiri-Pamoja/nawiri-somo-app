"""#182: the capital-letter lessons have no screen to trace a whole name (until the board for words and names is bigger).
   Everything else in them stays: each capital guided and with dots, its small letter, "which name begins with …",
   and the two pairs written freely at the end."""

# every capital-letter lesson, generated 5 times (the order of the tasks is random)
SESSIONS = """()=>PATH.filter(u=>u.kind==='CAP').map(u=>({id:u.id, letters:u.letters, runs:[0,1,2,3,4].map(()=>capSession(u).map(e=>(
  {t:e.t, text:e.text, lvl:e.lvl, kind:e.kind, ans:e.ans, opts:(e.opts||[]).map(o=>o.v), say:e.sayIt&&e.sayIt.id})))}))"""

def test_no_whole_name_to_trace(page):
    names = page.evaluate("()=>Object.values(NAMES)")
    units = page.evaluate(SESSIONS)
    assert [u['id'] for u in units] == [f'B_cap{i}' for i in range(6)]
    bad = [(u['id'], e['text'], e['lvl']) for u in units for q in u['runs'] for e in q if e['t'] == 'write' and e['text'] in names]
    assert bad == []

def test_the_other_tasks_stay(page):
    names = page.evaluate("()=>NAMES")
    for u in page.evaluate(SESSIONS):
        L = u['letters']
        for q in u['runs']:
            wr = [e for e in q if e['t'] == 'write']
            # each capital: guided, then dots; then one free writing of the first two pairs, the last screen
            assert [(e['text'], e['lvl']) for e in wr[:-1]] == [(c, lvl) for c in L for lvl in (1, 2)], u['id']
            assert (wr[-1]['text'], wr[-1]['lvl']) == (' '.join(c + c.lower() for c in L[:2]), 3) and q[-1] == wr[-1], u['id']
            small = [e for e in q if e['kind'] == 'cap']                     # which small letter belongs to it: once per capital
            assert sorted(e['ans'] for e in small) == sorted(c.lower() for c in L), u['id']
            assert all(e['ans'] in e['opts'] and len(e['opts']) == 4 for e in small), u['id']
            name = [e for e in q if e['kind'] == 'name']                     # which name begins with …: up to three, spoken
            assert len(name) == min(3, len(L)) and len({e['ans'] for e in name}) == len(name), u['id']
            for e in name:
                c = e['ans'][0]
                assert c in L and e['ans'] == names[c] and e['say'] == 'name_' + c.lower(), (u['id'], e)
                assert len(e['opts']) == 3 and e['ans'] in e['opts'] and all(o in names.values() for o in e['opts']), (u['id'], e)
            assert len(q) == len(wr) + len(small) + len(name), u['id']       # nothing else

def test_names_and_their_items_are_unchanged(page):
    r = page.evaluate("()=>({n:Object.keys(NAMES).length, a:NAMES.A, items:Object.keys(NAMES).every(L=>I('name_'+L.toLowerCase()) && I('name_'+L.toLowerCase()).en===NAMES[L])})")
    assert r == {'n': 26, 'a': "Achieng'", 'items': True}
