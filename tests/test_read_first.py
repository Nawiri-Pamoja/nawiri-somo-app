"""Issue #161: in a letter lesson a new picture word is read first (pick n>p, silent until the answer), then shown and
heard (meet), then built (arr). A wrong answer on that first reading costs no star; it is re-asked later in the lesson
(the re-ask counts) and still noted as missed. A wrong answer on any other task still counts."""

KID = """()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'B',seeds:0,stars:{},prog:{}}];S.cur='p1';save()}"""

# the drill tasks of each word in one generated letter lesson: [word id, task, index, first, prompt side, text of the prompt]
ORDER = """(id)=>{const u=PATH.find(x=>x.id===id), out=[];
  letterSession(u).forEach((ex,i)=>{ if(!ex.it || ex.it.kind!=='w' || !['pick','meet','arr'].includes(ex.t)) return;
    out.push([ex.it.id, ex.t==='pick'?ex.mode:ex.t, i, !!ex.first, ex.t==='pick'?pickSt(ex).a:null]); });
  return out}"""

# Plays one letter lesson without the screens' own taps. wrong(ex) says which answers are wrong.
# Returns the stars, graded/right counts, the missed words and the word of each choice task in order (with re-asks).
PLAY = """([id, rule])=>{const u=PATH.find(x=>x.id===id); startSession(u, sessionFor(u)); let g=0, done=false;
  const seq=[], wrong={
    first: ex=>ex.first && !ex.re && !done && (done=true),                      // the first reading of one word
    every: ex=>ex.first && !ex.re,                                              // the first reading of every word
    twice: ex=>ex.first && (!done || ex.re) && (done=true),                     // one first reading and its re-ask
    other: ex=>ex.t==='arr' && !ex.re && !done && (done=true)}[rule];          // one other task (tiles)
  while(view==='ses' && g++<300){ const ex=cur(), graded=!['meet','lintro','write','blend','book','part','say'].includes(ex.t)||ex.lvl===3;
    if(ex.t==='pick') seq.push([ex.it.id, !!ex.first, !!ex.re]);
    exDone(!(graded && wrong(ex)), graded?undefined:false); }
  return {stars:ses.res.stars, graded:ses.graded, right:ses.right, miss:Object.keys(ses.miss), seq}}"""


def test_a_new_word_is_read_before_it_is_shown_and_heard(page):
    page.evaluate(KID)
    units = page.evaluate("()=>PATH.filter(u=>u.kind==='LT'&&u.stage==='B').map(u=>u.id)")
    assert len(units) > 20, units
    bad, words = [], 0
    for uid in units:
        for _ in range(10):
            tasks = page.evaluate(ORDER, uid)
            for w in {t[0] for t in tasks if t[1] == 'meet'}:
                words += 1
                mine = [t for t in tasks if t[0] == w]
                npick = [t for t in mine if t[1] == 'n>p']
                meet = [t for t in mine if t[1] == 'meet']
                arr = [t for t in mine if t[1] == 'arr']
                if not npick or len(meet) != 1:
                    bad.append((uid, w, 'missing', mine)); continue
                if not (npick[0][2] < meet[0][2]) or any(a[2] < meet[0][2] for a in arr):
                    bad.append((uid, w, 'order', mine))
                if not npick[0][3] or npick[0][4] != 'n':            # marked as first reading; the prompt is text, no voice
                    bad.append((uid, w, 'prompt', npick[0]))
    assert words > 60, words
    assert bad == [], bad[:5]


def test_the_first_reading_prompt_stays_silent(page):
    page.evaluate(KID)
    page.evaluate("""()=>{window._said=[]; const sl=sayLuo, sb=sayBoth; sayLuo=(it,...a)=>{_said.push(it&&it.id);return sl(it,...a)};
      sayBoth=(it,...a)=>{_said.push(it&&it.id);return sb(it,...a)};
      const u=PATH.find(x=>x.id==='B_l_k'), q=sessionFor(u); startSession(u, q.slice(q.findIndex(e=>e.first)))}""")
    page.wait_for_timeout(600)
    r = page.evaluate("()=>({t:cur().t, first:!!cur().first, it:cur().it.id, said:_said.slice(), spk:!!document.querySelector('.bigspk')})")
    assert r['t'] == 'pick' and r['first'] and not r['spk'], r
    assert r['it'] not in r['said'], r                           # the word is not spoken before the child answers
    page.evaluate("()=>exDone(true)")                               # then the meet screen shows and says it
    page.wait_for_timeout(300)
    m = page.evaluate("()=>({t:cur().t, it:cur().it.id, said:_said.slice()})")
    assert m['t'] == 'meet' and m['it'] == r['it'] and r['it'] in m['said'], m


def test_a_wrong_first_reading_costs_no_star(page):
    page.evaluate(KID)
    for uid in ['B_l_m', 'B_l_t', 'B_l_k']:
        for rule in ['first', 'every']:
            r = page.evaluate(PLAY, [uid, rule])
            assert r['stars'] == 3 and r['right'] == r['graded'], (uid, rule, r)
            missed = [s[0] for s in r['seq'] if s[1] and not s[2]][:1 if rule == 'first' else None]
            assert missed and all(m in r['miss'] for m in missed), (uid, rule, r)
            for m in missed:                                       # asked again later in the lesson, as a re-ask
                assert [m, True, True] in r['seq'], (uid, rule, m, r['seq'])


def test_other_wrong_answers_still_count(page):
    page.evaluate(KID)
    for uid in ['B_l_m', 'B_l_k']:
        r = page.evaluate(PLAY, [uid, 'twice'])                  # the re-ask of a first reading counts as usual
        assert r['right'] == r['graded'] - 1, (uid, r)
        r = page.evaluate(PLAY, [uid, 'other'])
        assert r['right'] == r['graded'] - 1, (uid, r)
    # many wrong answers outside the first readings still lower the stars
    r = page.evaluate("""()=>{const u=PATH.find(x=>x.id==='B_l_k'); startSession(u, sessionFor(u)); let g=0;
      while(view==='ses' && g++<300){ const ex=cur(), graded=!['meet','lintro','write','blend','book','part','say'].includes(ex.t)||ex.lvl===3;
        exDone(!!ex.first || ex.t==='write', graded?undefined:false); }
      return ses.res.stars}""")
    assert r == 1, r
