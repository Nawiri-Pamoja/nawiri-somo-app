"""#159: the review 🔁 takes the most overdue items first (oldest due date, then the lower box), not a random pick."""

# A profile with `nw` due, solvable words and the letters `lts` due; ages[i] = days item i is overdue, boxes[i] its box
# (words first, then letters). Returns the ids of `n` review sessions (each exercise → its item) and the items by age.
SETUP = """([start, nw, lts, ages, boxes, n]) => {ctx={av:'🦁',name:'Ann'};mkP('en',start);const p=P(),t=dayN();
  LIT_SEQ.forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
  const can=canDo(p), ws=KIND.w.filter(it=>reviewModes(p,it,can).length).slice(0,nw), ls=lts.map(l=>I('lt_'+l)), all=ws.concat(ls);
  p.prog={}; all.forEach((it,i)=>p.prog[it.id]={b:boxes?boxes[i]:0,d:t-ages[i]});
  const runs=[]; for(let k=0;k<n;k++) runs.push(reviewSession(p).map(e=>e.lt||(e.it&&e.it.id)));
  return {ids:all.map(it=>it.id), due:reviewDue(p).length, runs}}"""


def test_review_takes_the_twelve_oldest_words(page):
    ages = [(i * 7) % 30 + 1 for i in range(30)]                     # 30 different dates, not in path order
    r = page.evaluate(SETUP, ['C', 30, [], ages, None, 5])
    assert r['due'] == 30
    oldest = {r['ids'][i] for i in sorted(range(30), key=lambda i: -ages[i])[:12]}
    for run in r['runs']:
        assert len(run) == 12 and set(run) == oldest


def test_review_takes_at_most_four_letters_the_oldest_first(page):
    lts = ['a', 'm', 'o', 't', 'i', 'k', 'u', 'n']
    ages = [i + 1 for i in range(20)] + [3, 9, 1, 12, 7, 2, 10, 5]   # 20 words, then 8 letters
    r = page.evaluate(SETUP, ['C', 20, lts, ages, None, 5])
    assert r['due'] == 28
    letters = {'lt_' + l for l in ['t', 'u', 'm', 'i']}                # ages 12, 10, 9, 7
    words = {r['ids'][i] for i in range(19, 11, -1)}                  # ages 20 … 13: the 8 oldest words
    for run in r['runs']:
        assert len(run) == 12 and {x for x in run if x.startswith('lt_')} == letters
        assert {x for x in run if not x.startswith('lt_')} == words


def test_same_date_lower_box_first(page):
    ages = [5] * 20
    boxes = [3] * 10 + [1] * 10
    r = page.evaluate(SETUP, ['C', 20, [], ages, boxes, 5])
    low = set(r['ids'][10:])
    for run in r['runs']:
        assert len(run) == 12 and low <= set(run)


def test_ties_come_in_any_order(page):
    # 11 old words, then two with the same date and box for the one place left: over many sessions both get it
    ages = [20 + i for i in range(11)] + [5, 5] + [1] * 5
    r = page.evaluate(SETUP, ['C', 18, [], ages, None, 40])
    a, b = r['ids'][11], r['ids'][12]
    got = [(a in run, b in run) for run in r['runs']]
    assert all(x != y for x, y in got)                                  # always exactly one of the two
    assert (True, False) in got and (False, True) in got


def test_twelve_or_fewer_due_all_come(page):
    for nw, lts in ((7, []), (9, ['a', 'm', 'o'])):
        ages = [(i * 5) % 13 + 1 for i in range(nw + len(lts))]
        r = page.evaluate(SETUP, ['C', nw, lts, ages, None, 3])
        assert r['due'] == len(r['ids'])
        for run in r['runs']:
            assert sorted(run) == sorted(r['ids'])
