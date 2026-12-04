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

def test_no_f_in_review_sentences_before_the_f_lesson(page):
    assert page.evaluate(F_SHOWN, 40)['tf'] == []

def test_stage_b_review_sentences_use_only_known_letters(page):
    """Issue #24: the true/false sentences in the stage-B reviews use only letters taught before (like the booklets),
       and syllable tiles never start with a consonant cluster that was not taught as a unit (mtoka → mto|ka)."""
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'T'};mkP('en','B'); const bad=[], tiles=new Set(); let tf=0;
      PATH.filter(u=>u.stage==='B'&&(u.kind==='LR'||u.kind==='LT')).forEach(u=>{ const K=new Set(u.known.concat("'"));
        for(let r=0;r<20;r++) sessionFor(u).forEach(ex=>{
          if(ex.t==='tf'){ tf++; const m=LG(ex.text).filter(g=>!K.has(g)); if(m.length) bad.push(u.id+': '+ex.text); }
          if(ex.t==='arr'&&ex.extra==='syl') ex.parts.forEach(p=>{ const g=LG(p); if(g.length>1&&!isV(g[0])&&!isV(g[1])&&!/^[wy]$/.test(g[1])&&!['mb','nd','nj'].includes(g[0]+g[1])) tiles.add(luoOf(ex.it)+' '+ex.parts.join('|')); }); }); });
      return {bad:[...new Set(bad)], tf, tiles:[...tiles].sort()}}""")
    assert r['bad'] == [] and r['tf'] > 50, r
    assert r['tiles'] == [], r['tiles']

def test_answers_are_counted_per_skill(page):
    """Issue #64, step 1: every graded answer counts for one skill (right / graded + the last 50 answers). Nothing is shown yet."""
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'Ann'};mkP('en','B');const p=P();
      const map={apic:skillOf({t:'pick',mode:'a>p'}),npic:skillOf({t:'pick',mode:'n>p'}),pten:skillOf({t:'pick',mode:'p>t'}),
        first:skillOf({t:'ch',kind:'first'}),spell:skillOf({t:'arr',spell:true}),build:skillOf({t:'arr'}),say:skillOf({t:'say'}),
        tfen:skillOf({t:'tf',lang:'en'}),tfluo:skillOf({t:'tf',lang:'luo'}),kb:skillOf({t:'kb'}),write:skillOf({t:'write'}),meet:skillOf({t:'meet'})};
      const play=(u,ok)=>{startSession(u,sessionFor(u));let g=0;while(view==='ses'&&g++<300){const ex=cur();
        const graded=!['meet','lintro','eintro','write','blend','book','part','say'].includes(ex.t)||ex.lvl===3;exDone(ok,graded?undefined:false);}};
      play(PATH.find(x=>x.id==='B_l_a'),true); const right=JSON.parse(JSON.stringify(p.skill));
      for(let i=0;i<60&&p.skill.read.n<=50;i++) play(PATH.find(x=>x.id==='B_l_a'),false);
      play(PATH.find(x=>x.kind==='W'&&x.stage!=='B'&&x.stage!=='B2'),true);
      return {map,right,read:p.skill.read,en:p.skill.en,saved:JSON.parse(localStorage.np2).profiles[0].skill.read.n===p.skill.read.n}}""")
    assert r['map'] == {'apic': 'listen', 'npic': 'read', 'pten': 'en', 'first': 'listen', 'spell': 'write', 'build': 'en', 'say': 'speak',
                        'tfen': 'en', 'tfluo': 'read', 'kb': 'read', 'write': 'write', 'meet': None}
    assert {'listen', 'read', 'write'} <= set(r['right']) and all(v['ok'] == v['n'] > 0 and v['last'] == '1' * min(v['n'], 50) for v in r['right'].values())
    read = r['read']
    assert read['n'] > 50 and read['ok'] == r['right']['read']['ok'] and read['last'] == '0' * 50    # only the recent answers are kept
    assert r['en']['n'] > 0 and r['saved']

# Daily review 🔁 (issue #20): tasks only in modes the child can already do.
REVIEW = """([start, letters, n]) => {ctx={av:'🦁'};mkP('en',start);const p=P();
  (letters==='all'?LIT_SEQ:letters).forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
  KIND.w.slice(0,300).forEach(it=>p.prog[it.id]={b:0,d:0});
  const can=canDo(p),ex=[];for(let i=0;i<n;i++)reviewSession(p).forEach(e=>ex.push(e));
  return {en:can.en,due:reviewDue(p).length,ex:ex.map(e=>({t:e.t,m:e.mode||'',spell:!!e.spell,luo:e.it?luoOf(e.it):'',read:e.it?LG(luoOf(e.it)).every(g=>can.K.has(g)):false}))}}"""

def test_review_stage_a_child_only_hears_and_taps_pictures(page):
    r = page.evaluate(REVIEW, ['A', [], 20])
    assert not r['en'] and r['due'] > 0 and r['ex']
    assert {(e['t'], e['m']) for e in r['ex']} == {('pick', 'a>p')}
    # no voice for the words: nothing solvable is due, so no 🔁 on the path and an empty Play tile
    page.evaluate("()=>{S.set.entts=false;go('home')}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>reviewDue(P()).length") == 0 and page.locator('#app .due').count() == 0
    page.evaluate("()=>go('games')"); page.wait_for_timeout(100)
    assert page.locator('#app .tile.off[disabled][data-g=rev]').count() == 1

def test_review_stage_b_child_reads_only_dholuo_it_knows(page):
    r = page.evaluate(REVIEW, ['B', ['a', 'm', 'o', 't', 'i', 'k', 'u', 'n', 'l', 'e', 'p', 'r'], 30])
    modes = {e['m'] for e in r['ex'] if e['t'] == 'pick'}
    assert not r['en'] and not any(e['spell'] for e in r['ex'])
    assert modes <= {'a>p', 'n>p', 'p>n'} and {'n>p', 'p>n'} & modes
    assert all(e['read'] for e in r['ex'] if e['t'] == 'kb' or e['m'] in ('n>p', 'p>n'))

def test_review_b2_child_still_gets_no_english_text(page):
    r = page.evaluate(REVIEW, ['B', 'all', 20])
    assert not r['en'] and {e['m'] for e in r['ex'] if e['t'] == 'pick'} <= {'a>p', 'n>p', 'p>n'}
    assert not any(e['t'] == 'arr' for e in r['ex'])

def test_review_c_child_may_get_every_mode(page):
    r = page.evaluate(REVIEW, ['C', [], 30])
    modes = {e['m'] for e in r['ex'] if e['t'] == 'pick'}
    assert r['en'] and {'a>p', 'n>t', 'a>t', 'p>t'} <= modes and any(e['spell'] for e in r['ex'])
    assert page.evaluate("()=>reviewModes(P(),I('ani_dog'))").count('n>t') == 1
