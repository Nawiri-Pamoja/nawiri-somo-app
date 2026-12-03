"""Mastery rule, letters in the daily review and the reading check, the letter f."""
import pytest

def test_mastery_needs_two_stars_but_nobody_gets_stuck(page):
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'Ann'};mkP('en','B');const p=P(),u=PATH.find(x=>x.id==='B_l_a'),fr0=frontier(p);
      const play=()=>{startSession(u,sessionFor(u));let g=0;while(view==='ses'&&g++<200){const ex=cur();const graded=!['meet','lintro','write','blend','book','part','say'].includes(ex.t)||ex.lvl===3;exDone(false,graded?undefined:false);}};
      play(); const one={stars:p.stars[u.id],moved:frontier(p)!==fr0,title:document.querySelector('.res .tt').textContent};
      play(); play(); return {one, passed:passed(p,u), moved:frontier(p)!==fr0}}""")
    assert r['one']['stars'] == 1 and not r['one']['moved'] and 'Tem kendo' in r['one']['title']
    assert r['passed'] and r['moved']

def test_hard_letters_come_back_in_review(page):
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','B');const u=PATH.find(x=>x.id==='B_l_a');startSession(u,sessionFor(u));
      let g=0;while(view==='ses'&&g++<200)exDone(false);const p=P();Object.keys(p.prog).forEach(k=>p.prog[k].d=0);
      return {tracked:Object.keys(p.prog).filter(k=>k.startsWith('lt_')),review:reviewSession(p).filter(e=>e.lt).length}}""")
    assert r['tracked'] == ['lt_a'] and r['review'] >= 1

def test_reading_check_runs_on_time_and_is_saved(page):
    page.evaluate("()=>{ctx={av:'🦁'};mkP('en','B');startCheck(P().id)}")
    parts = page.evaluate("()=>ses.q.filter(e=>e.t==='part').map(e=>e.name)")
    assert parts == ['letters', 'words', 'sentences', 'writing']
    page.evaluate("()=>{cur().secs=3;X.part()}")
    page.evaluate("()=>{const ex=cur();X.ch(ex.opts.findIndex(o=>o.id===ex.ans))}")
    page.wait_for_timeout(3600)
    assert page.evaluate("()=>cur().t+':'+cur().name") == 'part:words'          # time is up → next part
    for _ in range(2): page.evaluate("()=>{cur().secs=1;X.part()}"); page.wait_for_timeout(1500)
    page.evaluate("()=>X.part()")
    for _ in range(4): page.evaluate("()=>{const ex=cur();LG(luoOf(ex.it)).forEach(g=>X.kb(g))}"); page.wait_for_timeout(1500)
    c = page.evaluate("()=>[view,P().checks.length,P().checks[0].r.letters.ok,P().checks[0].r.writing.ok]")
    assert c == ['chkres', 1, 1, 4]

def test_changed_english_word_keeps_its_id(page):
    assert page.evaluate("()=>[I('go_bicycle') && I('go_bicycle').en, !!I('go_bike'), I('sch_book').pic]") == ['bike', False, '📖']

def test_letter_f_is_taught_last(page):
    r = page.evaluate("""()=>{const u=PATH.find(x=>x.id==='B_l_f'), q=sessionFor(u);
      return {last:LIT_SEQ.slice(-2), kw:KEYW.f, has:!!u, drills:q.filter(e=>e.it).map(e=>luoOf(e.it)).includes('ofuko')}}""")
    assert r == {'last': ['h', 'f'], 'kw': 'home_bag', 'has': True, 'drills': True}

# Builds every stage-B lesson before the f lesson 40 times (sessions are random) and collects the Dholuo text it shows that contains f.
# Not counted: f as a look-alike in the letter grids (a letter, not a word).
F_SHOWN = """(reps)=>{ctx={av:'🦁',name:'T'};mkP('en','B');
  const B=PATH.filter(u=>u.stage==='B'), out={tf:new Set(), first:new Set(), other:new Set()};
  const add=(k,s)=>{ if(s && LG(s).includes('f')) out[k].add(s); };
  B.slice(0, B.findIndex(u=>u.id==='B_l_f')).forEach(u=>{ (u.ids||[]).forEach(id=>add('other',luoOf(I(id))));
    for(let r=0;r<reps;r++){ const q=sessionFor(u); if(!q.length) continue; startSession(u,q);
      q.forEach((ex,i)=>{ ses.i=i; render(); const k=ex.t==='tf'?'tf':ex.kind==='first'?'first':'other', st=ex.st||{};
        add(k,ex.text); if(ex.it) add(k,luoOf(ex.it)); (ex.kind==='first'?ex.opts:[]).forEach(o=>add(k,luoOf(o)));
        if(ex.t==='pick'&&st.b!=='p') st.opts.forEach(o=>add(k,luoOf(o))); (st.tiles||[]).forEach(t=>add(k,t)); }); } });
  view='home'; return {tf:[...out.tf], first:[...out.first], other:[...out.other]}}"""

def test_no_f_word_in_stage_b_before_the_f_lesson(page):
    """Words, drills, tiles, writing and booklets. The words under the pictures after a first-sound answer are
       whole words by design (any letter, not only f) and are not counted here."""
    assert page.evaluate(F_SHOWN, 40)['other'] == []

@pytest.mark.xfail(strict=True, reason='issue #24: review sentences are not filtered by known letters (e.g. "aneno ofuko"). Remove this mark when #24 is fixed.')
def test_no_f_in_review_sentences_before_the_f_lesson(page):
    assert page.evaluate(F_SHOWN, 40)['tf'] == []
