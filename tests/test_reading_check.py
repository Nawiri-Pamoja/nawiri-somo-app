"""Reading check (issue #110, decided by Philipp): no stars, the EGRA stop rule (10 wrong answers at the start end a part;
   a stopped letters part skips the others), “maybe guessed” and “not yet: r, ny …” only on the Learners page,
   “📏 due” after 4 weeks, old stored checks still show. All answers are given by calling the app's functions
   (no waiting for timers), so nothing depends on luck."""

START = "()=>{ctx={av:'🦁',name:'Ann'};mkP('en','B');startCheck(P().id)}"
# answer the current item: right or wrong, fast (just after it appeared) or slow, through the real tap handler
ANSWER = """([ok, fast])=>{const ex=cur(); if(!fast) ses.t0=Date.now()-5000;
  if(ex.t==='ch'){const o=ex.opts.map(x=>x.id); X.ch(ok?o.indexOf(ex.ans):o.findIndex(x=>x!==ex.ans));}
  exDone(ok);}"""


def answer(page, ok, fast=False):
    page.evaluate(ANSWER, [ok, fast])


def learners(page):
    page.evaluate("()=>{learnOK=true;go('learners')}"); page.wait_for_timeout(50)
    return page.locator('.lrn').first.inner_text()


def test_no_stars_and_a_stopped_letters_part_skips_the_rest(page):
    page.evaluate(START); page.evaluate("()=>X.part()")
    for _ in range(10): answer(page, False)
    r = page.evaluate("()=>[view, P().checks.length, P().checks[0].r]")
    assert r[0] == 'chkres' and r[1] == 1
    res = r[2]
    assert {k: res['letters'][k] for k in ('ok', 'n', 'stop')} == {'ok': 0, 'n': 10, 'stop': 1}
    assert all(res[n] == {'ok': 0, 'n': 0, 'skip': 1} for n in ('words', 'sentences', 'writing'))
    assert len(res['letters']['miss']) >= 5                       # the missed letters, in path order
    order = page.evaluate("()=>LIT_SEQ")
    assert res['letters']['miss'] == sorted(res['letters']['miss'], key=order.index)
    t = page.inner_text('#app')
    assert '⭐' not in t and 'Erokamano' in t and t.count('not yet') == 3
    page.wait_for_timeout(1200)                                   # no timer of the check fires afterwards
    assert page.evaluate("()=>view") == 'chkres'
    row = learners(page)
    assert '🔤 0 (stopped early)' in row and '📖 not yet · 📜 not yet · ✏️ not yet' in row and 'not yet: ' in row


def test_ten_wrong_answers_end_a_later_part_but_one_right_answer_keeps_it_going(page):
    page.evaluate(START); page.evaluate("()=>{cur().secs=0;X.part()}")
    answer(page, True)
    for _ in range(12): answer(page, False)                       # one right at the start: no stop
    assert page.evaluate("()=>cur().part") == 'letters'
    while page.evaluate("()=>cur().part") == 'letters': answer(page, True)
    assert page.evaluate("()=>cur().t+':'+cur().name") == 'part:words'
    page.evaluate("()=>{cur().secs=0;X.part()}")
    for _ in range(10): answer(page, False)
    assert page.evaluate("()=>[view, cur().t+':'+cur().name, ses.chk.words.stop, !!ses.chk.letters.stop]") == ['ses', 'part:sentences', 1, False]


def test_fast_taps_show_maybe_guessed_only_to_adults(page):
    page.evaluate(START); page.evaluate("()=>{cur().secs=0;X.part()}")
    for k in range(12): answer(page, k % 3 == 0, fast=k < 7)      # 7 of 12 fast taps, right and wrong
    page.evaluate("()=>finishCheck()")
    r = page.evaluate("()=>P().checks[0].r.letters")
    assert r['n'] == 12 and r['fast'] == 7 and not r.get('stop')
    assert 'guess' not in page.inner_text('#app') and '⭐' not in page.inner_text('#app')     # the child sees nothing of it
    row = learners(page)
    assert '🔤 maybe guessed (very fast taps)' in row and '🔤 4' in row
    # slow taps: no note
    page.evaluate(START); page.evaluate("()=>{cur().secs=0;X.part()}")
    for k in range(12): answer(page, k % 3 == 0, fast=k < 6)      # exactly half is not “more than half”
    page.evaluate("()=>finishCheck()")
    assert page.evaluate("()=>P().checks.at(-1).r.letters.fast") == 6
    page.evaluate("()=>{learnOK=true;go('learners')}")
    assert page.locator('.lrn').last.locator('.chkg').count() == 0


def test_not_yet_lists_missed_letters_in_path_order(page):
    page.evaluate(START); page.evaluate("()=>{cur().secs=0;X.part()}")
    items = page.evaluate("()=>ses.q.filter(e=>e.part==='letters').map(e=>e.l)")
    twice = next(l for l in items if items.count(l) == 2)
    wrong = [l for l in ['dh', 'r', 'ny', 'th'] if l in items and l != twice]
    assert len(wrong) >= 2
    seen = set()
    for l in items:
        ok = l not in wrong and not (l == twice and l not in seen)  # `twice`: wrong once, then right → not listed
        if l == twice: seen.add(l)
        answer(page, ok)
    page.evaluate("()=>finishCheck()")
    order = page.evaluate("()=>LIT_SEQ")
    want = sorted(wrong, key=order.index)
    assert page.evaluate("()=>P().checks[0].r.letters.miss") == want
    row = learners(page)
    assert 'not yet: ' + ', '.join(want) in row
    many = page.evaluate("()=>chkLine({at:0,r:{letters:{ok:1,n:12,miss:LIT_SEQ.slice(0,10)}}})")
    assert 'not yet: a, m, o, t, i, k, u, n …' in many


def test_check_due_after_four_weeks(page):
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'Ann'};mkP('en','B');const p=P(),out=[];
      out.push(checkDue(p)); p.stars.B_l_a=3; out.push(checkDue(p));
      p.checks=[{at:Date.now()-27*864e5,r:{}}]; out.push(checkDue(p));
      p.checks=[{at:Date.now()-29*864e5,r:{}}]; out.push(checkDue(p));
      p.dir='luo'; out.push(checkDue(p)); p.dir='en'; save(); return out}""")
    assert r == [False, True, False, True, False]
    assert '📏 due' in learners(page)
    page.evaluate("()=>{P().checks=[{at:Date.now()-86400000,r:{}}];save()}")
    assert '📏 due' not in learners(page)



def test_check_due_from_the_first_day_for_anyalo_somo(page):
    """#142: Anyalo somo has no letter lessons, so with no check it is due at once; Achako waits for a letter lesson."""
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'Ann'};mkP('en','C');const c=P(),out=[checkDue(c)];
      ctx={av:'🐘',name:'Ben'};mkP('en','A');const a=P(),l=PATH.find(u=>u.kind==='LT'&&u.stage==='B');
      out.push(checkDue(a)); a.stars[l.id]=3; out.push(checkDue(a));
      ctx={av:'🐒',name:'Cy'};mkP('luo','C');out.push(checkDue(P())); save(); return out}""")
    assert r == [True, False, True, False]
    rows = lambda: (page.evaluate("()=>{learnOK=true;go('learners')}"), page.wait_for_timeout(50),
                    page.locator('.lrn').all_inner_texts())[2]
    assert ['📏 due' in t for t in rows()] == [True, True, False]
    page.evaluate("()=>{S.profiles[0].checks=[{at:Date.now(),r:{}}];save()}")   # a check from today
    assert ['📏 due' in t for t in rows()] == [False, True, False]


def test_old_stored_checks_still_show(page):
    page.evaluate("""()=>{const old=n=>({at:Date.now()-n*864e5,r:{letters:{ok:n,n:20},words:{ok:3,n:8},sentences:{ok:2,n:5},writing:{ok:1,n:4}}});
      ctx={av:'🦁',name:'Old'};mkP('en','B');P().checks=[old(40),old(10)];save();location.reload()}""")
    page.wait_for_timeout(600)
    row = learners(page)
    assert '🔤 10 ▼30' in row and '📖 3 · 📜 2 · ✏️ 1' in row and 'not yet' not in row and 'guess' not in row
    page.evaluate("()=>go('chkres',{pid:S.profiles[0].id})")
    t = page.inner_text('#app')
    assert 'Erokamano' in t and '⭐' not in t and '▼ 30' in t
