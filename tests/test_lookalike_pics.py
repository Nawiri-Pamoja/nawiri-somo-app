"""Issue #116: pictures that look alike at card size (🧑🏿 head, 🧔🏿 beard, 👦🏿 boy …) never appear in the same task:
   picture choices (options(): lessons, review, two players), the first-sound task (firstSound()) and the memory board.
   The groups are data: PIC_LOOKALIKE in src/data_words.js."""

def test_groups_are_known_ids_each_in_one_group(page):
    r = page.evaluate("""()=>{const g=PIC_LOOKALIKE.trim().split('\\n').map(l=>l.trim().split(/\\s+/)), ids=[].concat(...g);
      return {n:g.length, missing:ids.filter(id=>!I(id)), twice:ids.filter((id,i)=>ids.indexOf(id)!==i), small:g.filter(x=>x.length<2),
        head:lookAlike(I('bod_head'),I('bod_beard')), dog:lookAlike(I('ani_dog'),I('ani_cat')), sun:lookAlike(I('bod_head'),I('ani_cow'))}}""")
    assert r['missing'] == [] and r['twice'] == [] and r['small'] == [], r
    assert r['n'] >= 12 and r['head'] and not r['dog'] and not r['sun']

# what one task shows together: the choices of a picture task, the first-sound pictures
CHECK = """const bad=new Set(); let n=0;
  const same=(where,its)=>{ n++; its.forEach((x,i)=>its.slice(i+1).forEach(y=>{ if(lookAlike(x,y)) bad.add(where+': '+x.id+' + '+y.id); })); };
  const look=(where,q)=>q.forEach(ex=>{ const st=ex.st||{};
    if(ex.t==='pick'&&(st.a==='p'||st.b==='p')) same(where+' '+ex.mode,st.opts);
    if(ex.t==='ch'&&ex.kind==='first') same(where+' first',ex.opts); });"""

def test_lessons_never_show_lookalike_pictures_together(page):
    """Every unit of the English path, built 10 times (startSession works out the choices, as when it is played)."""
    r = page.evaluate("""(reps)=>{ctx={av:'🦁'};mkP('en','A'); """ + CHECK + """ const empty=new Set(); let few=0;
      PATH.forEach(u=>{ for(let k=0;k<reps;k++){ const q=sessionFor(u), m=q.length; if(!m) continue; startSession(u,q);
        if(!q.length) empty.add(u.id); few+=m-q.length; look(u.id,q);
        q.forEach((ex,i)=>{ if(ex.t==='pick'||ex.t==='ch'){ ses.i=i; render(); } }); } });
      view='home'; return {bad:[...bad].sort(), empty:[...empty], n, few, units:PATH.length}}""", 10)
    assert r['units'] > 200 and r['n'] > 5000, r
    assert r['empty'] == [], r['empty']
    assert r['bad'] == [], r['bad'][:20]

PROFILE = """(start)=>{ctx={av:'🦁'};mkP('en',start);const p=P(); KIND.w.forEach(it=>p.prog[it.id]={b:0,d:0}); save(); const can=canDo(p);"""

def test_review_and_games_never_show_lookalike_pictures_together(page):
    for start in ['B', 'B2', 'C', 'D']:
        r = page.evaluate(PROFILE + CHECK + """
          for(let k=0;k<25;k++){ const q=reviewSession(p); startSession({id:null},q); look('review',q); }
          const levels=new Set();
          for(let k=0;k<25;k++){ view='home'; go('memory',{}); levels.add('memory '+ctx.lv); same('memory',(ctx.cards||[]).filter(c=>c.t==='a').map(c=>c.w));
            view='home'; go('duel',{}); levels.add('duel '+ctx.lv); for(let j=0;j<4;j++){ if(ctx.b==='p') same('duel '+ctx.lv,ctx.opts); duelNext(); } }
          view='home'; return {bad:[...bad].sort(), n, levels:[...levels].sort()}}""", start)
        assert r['n'] > 50, (start, r)
        assert r['bad'] == [], (start, r['bad'][:20])

def test_read_level_games_and_review_keep_clear_and_readable_choices(page):
    """A stage-B child who passed every letter lesson: read level. More pictures are clear ones (kidPic), Dholuo text
       choices only words it can read, also when look-alikes are left out."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','B');const p=P();LIT_SEQ.forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
      KIND.w.forEach(it=>p.prog[it.id]={b:0,d:0}); save(); const can=canDo(p), bad=new Set(); let n=0;
      for(let k=0;k<25;k++){ const q=reviewSession(p); startSession({id:null},q);
        q.forEach(ex=>{ const st=ex.st||{}; if(ex.t!=='pick'||!['n>p','p>n'].includes(ex.mode)) return; n++;
          st.opts.forEach(o=>{ if(st.b==='p'&&!kidPic(o,can.sh)) bad.add('unclear '+o.id); if(st.b==='n'&&!decodable(o,can.K)) bad.add('unreadable '+o.id); });
          st.opts.forEach((x,i)=>st.opts.slice(i+1).forEach(y=>{ if(lookAlike(x,y)) bad.add('look '+x.id+' '+y.id); })); });
        view='home'; go('duel',{}); for(let j=0;j<4;j++){ n++; ctx.opts.forEach(o=>{ if(!kidPic(o,can.sh)) bad.add('duel '+o.id); }); duelNext(); } }
      view='home'; return {bad:[...bad], n, lv:ctx.lv}}""")
    assert r['lv'] == 'read' and r['n'] > 100, r
    assert r['bad'] == [], r['bad']

def test_one_group_alone_does_not_make_a_game(page):
    """Met only people pictures (one group): the memory board would show one pair at most, so its tile stays 🔒;
       the two-player game finds other pictures to choose from and opens."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','A');const p=P();
      ['bod_head','fam_man','fam_woman','fam_boy','fam_girl','fam_child'].forEach(id=>p.prog[id]={b:0,d:dayN()+5}); save(); go('games');
      const on=Object.fromEntries([...document.querySelectorAll('#app .tile')].map(b=>[b.dataset.g,!b.disabled]));
      go('memory',{}); const lock=!ctx.cards; go('duel',{}); const opts=ctx.opts.map(o=>o.id);
      return {mem:on.memory, duel:on.duel, lock, opts, look:ctx.opts.filter(o=>lookAlike(o,ctx.it)&&o!==ctx.it).length}}""")
    assert not r['mem'] and r['lock'], r
    assert r['duel'] and len(r['opts']) == 4 and r['look'] == 0, r

def test_too_few_choices_leave_the_task_out(page):
    """A reading task whose other readable words are all look-alikes of the word: no other choice left, so the task is
       left out (never a bad picture, never a one-card task); the rest of the session stays."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','B'); const a=I('fam_boy'), b=I('fam_girl'), c=I('ani_dog');
      const q=[pk(a,'p>n',[a,b],2,1), pk(c,'n>p',[c,a],2,1), {t:'meet',it:c}]; startSession({id:null},q);
      return {n:q.length, kinds:q.map(e=>e.t+' '+(e.it&&e.it.id)), opts:q[0].st&&q[0].st.opts.map(o=>o.id)}}""")
    assert r['n'] == 2 and r['kinds'] == ['pick ani_dog', 'meet ani_dog'], r
    assert 'ani_dog' in r['opts'] and len(r['opts']) == 2, r
