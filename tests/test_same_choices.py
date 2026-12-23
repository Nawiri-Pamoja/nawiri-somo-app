"""Issue #326: “Hello!” is *Amosi!* now, the next phrase “I greet you.” is *Amosi.*: two entries whose Dholuo differs only
   in the mark at the end. options() (src/app_session.js) treats two texts as the same when they differ only in case or in
   the marks . ! ? at the end (sameKey()), for every entry: no task asks for *Amosi* and offers both English sentences, none
   asks for one of them and offers *Amosi!* and *Amosi.* as two choices. *Misawa* has left the course."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAIR = ['greet_hello', 'greet_i-greet-you']

def test_no_misawa_in_the_data():
    s = (ROOT / 'src' / 'data_talk.js').read_text(encoding='utf-8')
    assert 'Misawa' not in s
    assert 'Hello!|Amosi!' in s and 'I greet you.|Amosi.' in s
    assert 'Amosi. Adwaro tiyo gi kompyuta.' in s

def test_the_entries_keep_their_ids_and_english(page):
    r = page.evaluate("""()=>({h:[I('greet_hello').en,I('greet_hello').luo,I('greet_hello').sure], g:[I('greet_i-greet-you').en,I('greet_i-greet-you').luo],
      m:[I('d_meet_0').luo,I('d_meet_1').luo], c:I('d_cyber_0').luo, first:TOPICS.greet.ids.slice(0,2)})""")
    assert r['h'] == ['Hello!', 'Amosi!', True] and r['g'] == ['I greet you.', 'Amosi.'], r
    assert r['m'] == ['Amosi!', 'Amosi!'] and r['c'] == 'Amosi. Adwaro tiyo gi kompyuta.', r
    assert r['first'] == PAIR, r

def test_same_key_ignores_case_and_end_marks(page):
    r = page.evaluate("""()=>[sameKey('Amosi!')===sameKey('Amosi.'), sameKey('mama tedo rech.')===sameKey('Mama tedo rech.'),
      sameKey('Idhi nade?')===sameKey('idhi nade'), sameKey('Amosi')===sameKey('Amor'), sameKey(' Hello! ')]""")
    assert r == [True, True, True, False, 'hello'], r

# every choice task: the asked entry, its choices; never two choices that look the same, never a choice whose prompt side
# looks like the asked one, and where Dholuo is shown or spoken never the other entry of the pair (a task in English only,
# hear “Hello!” and tap its English text, may offer “I greet you.”: the two differ there)
CHECK = """const bad=new Set(); let n=0;
  const look=(where,ex)=>{ const st=ex.st, it=ex.it; if(!st||!st.opts) return; n++;
    const other=PAIR.find(id=>id!==it.id), ks=st.opts.map(o=>sameKey(val(o,st.b)));
    const luo=k=>d==='en'?k==='n'||k==='la':k==='t'||k==='a'||k==='la';   // a side that shows or speaks Dholuo
    if(PAIR.includes(it.id)&&(luo(st.a)||luo(st.b))&&st.opts.some(o=>o.id===other)) bad.add(where+' '+it.id+' '+st.a+'>'+st.b+': both of the pair');
    if(new Set(ks).size!==ks.length) bad.add(where+' '+it.id+' '+st.a+'>'+st.b+': '+ks.join(' / '));
    st.opts.forEach(o=>{ if(o!==it&&sameKey(val(o,st.a))===sameKey(val(it,st.a))) bad.add(where+' '+it.id+' '+st.a+'>'+st.b+': prompt '+o.id); }); };"""

def test_choices_for_the_pair_in_both_directions(page):
    """Each choice mode, built 200 times for both entries, a learner of English and a learner of Dholuo."""
    for d in ['en', 'luo']:
        r = page.evaluate("""([d,PAIR])=>{ctx={av:'🦁'};mkP(d,'C'); """ + CHECK + """
          const pool=TOPICS.greet.ids.map(I).filter(usable), modes=['t>n','n>t','a>t','a>n','la>n','la>t','n>p','p>n','t>p','p>t','a>p'];
          for(const id of PAIR) for(const m of modes) for(let k=0;k<200;k++){ const ex=pk(I(id),m,pool); pickSt(ex); look(d+' '+m,ex); }
          return {bad:[...bad].sort(), n}}""", [d, PAIR])
        assert r['n'] == 2 * 11 * 200, (d, r['n'])
        assert r['bad'] == [], (d, r['bad'][:20])

def test_greetings_lessons_and_the_two_player_game(page):
    """The lessons “Greetings” as they are played (sessionFor + startSession), 200 times each, both directions, and the
       choices of the two-player game for the pair (options() with a pool that holds both)."""
    for d in ['en', 'luo']:
        r = page.evaluate("""([d,PAIR])=>{ctx={av:'🦁'};mkP(d,'C'); """ + CHECK + """ let asked=0;
          const units=PATH.filter(u=>u.ids&&u.ids.some(id=>PAIR.includes(id)));
          for(const u of units) for(let k=0;k<200;k++){ const q=sessionFor(u); startSession(u,q);
            q.forEach(ex=>{ if(ex.t==='pick'){ look(u.id,ex); if(PAIR.includes(ex.it.id)) asked++; } }); }
          const pool=TOPICS.greet.ids.map(I).filter(usable);
          for(const id of PAIR) for(const b of ['t','n']) for(let k=0;k<200;k++){ const ex={it:I(id), st:{a:b==='t'?'n':'t', b}}; ex.st.opts=options(ex.it,ex.st.a,b,pool,4); look('duel',ex); }
          view='home'; return {bad:[...bad].sort(), n, asked, units:units.map(u=>u.id)}}""", [d, PAIR])
        assert r['units'] and r['asked'] > 400, (d, r)
        assert r['bad'] == [], (d, r['bad'][:20])

def test_match_accepts_the_same_text_with_another_end_mark(page):
    """A matching board with both entries: “Hello!” matched with *Amosi.* counts as right (the two cards look the same)."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','C'); const its=['greet_hello','greet_i-greet-you','greet_good-morning','greet_good-afternoon'].map(I);
      const q=[{t:'match',its},{t:'meet',it:its[2]}]; startSession({id:null},q); const st=cur().st;
      st.L=its.slice(); st.R=[its[1],its[0],its[2],its[3]]; X.mL(0); X.mR(0); const ok=!!st.done.greet_hello&&st.miss===0;
      X.mL(2); X.mR(3); view='home'; return {ok, miss:st.miss}}""")
    assert r == {'ok': True, 'miss': 1}, r

def test_no_tile_from_the_other_entry_of_the_pair(page):
    """The word tiles for *Amosi.* (“I greet you”): “Hello” is right for *Amosi!*, so it is never one of the extra tiles
       (review of PR #330); two extra tiles are still there."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','C'); const pool=TOPICS.greet.ids.map(I).filter(usable), it=I('greet_i-greet-you'), extra=new Set(), n=new Set();
      const el=document.createElement('div');
      for(let k=0;k<400;k++){ const ex={t:'arr',it,pool}; startSession({id:null},[ex]); EX.arr(ex,el); n.add(ex.st.tiles.length); ex.st.tiles.forEach(t=>extra.add(t.toLowerCase())); }
      view='home'; return {extra:[...extra], n:[...n], pool:pool.some(x=>x.id==='greet_hello')}}""")
    assert r['pool'] and 'hello' not in r['extra'] and len(r['extra']) > 5 and r['n'] == [5], r
