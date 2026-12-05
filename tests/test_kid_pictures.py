"""Issue #25: where a stage-B child reads a word or hears a first sound and taps a picture, every picture is one a small
   child names with that one Dholuo word (kidPic): no digits, small words, time, maths or computer words, no decoration
   pictures (~), no picture shared by words with different Dholuo names. The data flag "kid" overrides this."""

def test_unclear_pictures_are_computed_and_kid_overrides(page):
    r = page.evaluate("""()=>{const sh=sharedPics(), off=KIND.w.filter(it=>['num','gram','time','math','tech'].includes(it.topic)&&it.picOk);
      const b=I('sch_book'), was=kidPic(b); b.kid=true; const now=kidPic(b); delete b.kid;
      S.edits.home_broom={luo:'yweyo'}; const fixed=sharedPics().has(I('home_broom').pic); delete S.edits.home_broom;
      return {sh:[...sh].map(p=>KIND.w.filter(it=>it.picOk&&it.pic===p&&luoOf(it)).map(luoOf).sort().join('/')).sort(),
        off:off.length, offKid:off.filter(it=>kidPic(it)).length, deco:KIND.w.filter(it=>!it.picOk&&kidPic(it)).length,
        dog:kidPic(I('ani_dog')), was, now, fixed, broomNow:sharedPics().has(I('home_broom').pic)}}""")
    for pair in ["chung'/del", "kuyo/pi wang'", 'oywech/yweyo', 'luoko/sabun', 'buk/somo']:
        assert any(set(pair.split('/')) <= set(s.split('/')) for s in r['sh']), (pair, r['sh'])
    assert not any('baba' in s.split('/') for s in r['sh'])   # #118: father 👨🏿‍🍼 no longer shares 🧔🏿 with beard (yie tik)
    assert any({'chiemo', 'san'} <= set(s.split('/')) for s in r['sh'])
    assert r['off'] > 50 and r['offKid'] == 0 and r['deco'] == 0 and r['dog']
    assert not r['was'] and r['now']                     # 📖 buk/somo: out, unless the Dholuo speaker sets "kid"
    assert not r['fixed'] and r['broomNow']              # a correction that gives both the same name makes the picture clear again

# every stage-B letter lesson and review, built 15 times and rendered: what the child reads or hears and taps
LESSONS = """(reps)=>{ctx={av:'🦁',name:'T'};mkP('en','B'); const sh=sharedPics(), bad=new Set(), empty=[], few=[]; let n=0;
  const chk=(u,it,what)=>{ n++; if(!kidPic(it,sh)) bad.add(u.id+' '+what+': '+it.pic+' '+luoOf(it)); };
  PATH.filter(u=>u.stage==='B'&&(u.kind==='LT'||u.kind==='LR')).forEach(u=>{
    if(u.kind==='LT'&&decWords(u.known,true).filter(it=>LG(luoOf(it)).includes(u.l)).length<3) few.push(u.l);
    for(let r=0;r<reps;r++){ const q=sessionFor(u); if(!q.length){ empty.push(u.id); continue; } startSession(u,q);
      q.forEach((ex,i)=>{ ses.i=i; render(); const st=ex.st||{};
        if(ex.t==='ch'&&ex.kind==='first') ex.opts.forEach(o=>chk(u,o,'first'));
        if(ex.t==='kb') chk(u,ex.it,'kb');
        if(ex.t==='pick'&&(st.a==='p'||st.b==='p')&&I(ex.it.id).kind==='w') st.opts.forEach(o=>chk(u,o,ex.mode)); }); } });
  view='home'; return {bad:[...bad].sort(), empty, few, n}}"""

def test_stage_b_lessons_use_only_clear_pictures(page):
    r = page.evaluate(LESSONS, 15)
    assert r['empty'] == [] and r['n'] > 1000, r
    assert r['bad'] == [], r['bad']
    assert {'a', 'o', 'j'} <= set(r['few'])               # letters with too few clear words still build (checked above); j since #117 (🐃 jowi)

def test_letter_with_too_few_clear_words_falls_back(page):
    """Fewer than 3 clear picture words: the few words keep their drills with clear pictures around them,
       and the lesson gets tasks without a picture (find the letter)."""
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','B'); const u=PATH.find(x=>x.kind==='LT'&&x.l==='n'), o=PATH.find(x=>x.kind==='LT'&&x.l==='o');
      const words=decWords(u.known,true).filter(it=>LG(luoOf(it)).includes('n')).map(luoOf).sort(), q=sessionFor(u), qo=sessionFor(o);
      return {words, find:q.filter(e=>e.t==='find').length, read:q.filter(e=>e.t==='pick'&&e.mode==='n>p').map(e=>luoOf(e.it)),
        oFind:qo.filter(e=>e.t==='find').length, oRead:qo.filter(e=>e.t==='pick'&&e.mode==='n>p').length}}""")
    assert 'kano' not in r['words'] and r['words'] == ['mon', 'nam'], r     # 💾 kano is gone (the example in the issue)
    assert r['find'] == 2 and sorted(r['read']) == ['mon', 'nam']
    assert r['oFind'] == 2 and r['oRead'] == 0

def test_review_and_read_games_use_only_clear_pictures(page):
    r = page.evaluate("""()=>{ctx={av:'🦁'};mkP('en','B');const p=P();LIT_SEQ.forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
      KIND.w.forEach(it=>p.prog[it.id]={b:0,d:0}); const can=canDo(p), bad=new Set(); let n=0;
      for(let i=0;i<30;i++){ const q=reviewSession(p); startSession({id:null},q);
        q.forEach((ex,k)=>{ ses.i=k; render(); const st=ex.st||{};
          if(ex.t==='kb'){ n++; if(!kidPic(ex.it,can.sh)) bad.add('kb '+ex.it.pic); }
          if(ex.t==='pick'&&['n>p','p>n'].includes(ex.mode)) st.opts.forEach(o=>{ n++; if(!kidPic(o,can.sh)) bad.add(ex.mode+' '+o.pic+' '+luoOf(o)); });
          if(ex.t==='ch'&&ex.kind==='first') ex.opts.forEach(o=>{ n++; if(!kidPic(o,can.sh)) bad.add('first '+o.pic); }); }); }
      view='home'; go('memory',{}); const lv=ctx.lv, cards=(ctx.cards||[]).filter(c=>!kidPic(c.w,can.sh)).map(c=>c.w.pic);
      return {bad:[...bad], n, rd:can.rd.filter(it=>!kidPic(it,can.sh)).length, lv, cards}}""")
    assert r['n'] > 100 and r['bad'] == [], r['bad']
    assert r['rd'] == 0 and r['lv'] == 'read' and r['cards'] == []

def test_unclear_words_do_not_open_the_read_games(page):
    """Met: 3 clear words and 4 unclear ones (💾 kano, ✅ ee, ➕ medo, 10 apar). The read level needs GAME_MIN clear words;
       with only the 3 clear words met, the tiles stay 🔒."""
    setup = """(ids)=>{ctx={av:'🦁'};mkP('en','B');const p=P();LIT_SEQ.forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
      ids.forEach(id=>p.prog[id]={b:0,d:dayN()+5});save();go('games');
      return {lv:gameSetup(p,'memory').lv, on:[...document.querySelectorAll('#app .tile')].filter(b=>['memory','duel'].includes(b.dataset.g)).map(b=>!b.disabled)}}"""
    clear = ['ani_dog', 'nat_lake', 'bod_nose']
    unclear = page.evaluate("()=>KIND.w.filter(it=>['kano','ee','medo','apar'].includes(luoOf(it))&&!kidPic(it)).map(it=>it.id)")
    assert len(unclear) == 4, unclear
    r = page.evaluate(setup, clear + unclear)
    assert r['lv'] == 'hear'                               # not 'read': only 3 clear words to read
    r = page.evaluate(setup, clear)
    assert r['on'] == [False, False]
    page.evaluate("()=>go('memory',{})"); page.wait_for_timeout(100)
    assert page.inner_text('#app .card .pic') == '🔒'

# Issue #117: pictures children name differently carry the data flag "nokid" (🐃 "a cow", 🥤 "soda", ❓, 👑 …)
NOKID = ['ani_buffalo', 'ani_tilapia', 'ani_calf', 'food_pumpkin', 'verb_to-drink', 'sch_question', 'fam_people', 'fam_chief',
         'fam_brother', 'fam_sister', 'fam_friend', 'sch_number', 'sch_letter', 'nat_light', 'nat_wind', 'nat_cold',
         'verb_to-think', 'verb_to-see', 'verb_to-speak', 'verb_to-cook', 'verb_to-write', 'verb_to-buy']

def test_nokid_pictures_are_out_and_kid_brings_them_back(page):
    r = page.evaluate("""(ids)=>{const sh=sharedPics(), its=ids.map(id=>I(id));
      const back=its.map(it=>{it.kid=true; const k=kidPic(it,sh); delete it.kid; return k;});
      return {missing:ids.filter(id=>!I(id)), flag:its.filter(it=>it&&!it.nokid).map(it=>it.id), kid:its.filter(it=>it&&kidPic(it,sh)).map(it=>it.id),
        back:its.filter((it,i)=>it&&!back[i]).map(it=>it.id), all:KIND.w.filter(it=>it.nokid).length,
        sure:its.filter(it=>it&&luoOf(it)).length, dog:!I('ani_dog').nokid&&kidPic(I('ani_dog'),sh)}}""", NOKID)
    assert r['missing'] == [] and r['flag'] == [] and r['kid'] == [], r
    assert r['back'] == [], r['back']                    # "kid" (the Dholuo super-helper) wins over "nokid"
    assert r['all'] == len(NOKID) and r['sure'] == len(NOKID) and r['dog']    # the Dholuo word itself is unchanged

def test_first_sound_pool_has_no_english_reading_copies(page):
    """cvc_pot 🍲 is agulu like 🏺: the first-sound task must not show the same Dholuo word with another picture."""
    r = page.evaluate("""()=>{const bad=new Set(), nk=new Set(); let n=0;
      for(let k=0;k<20;k++) LIT_SEQ.forEach(l=>firstSound(l,3).forEach(e=>e.opts.forEach(o=>{ n++;
        if(['cvc','tr'].includes(o.topic)) bad.add(o.id); if(o.nokid) nk.add(o.id); })));
      return {bad:[...bad], nk:[...nk], n}}""")
    assert r['n'] > 500 and r['bad'] == [] and r['nk'] == [], r

# Issue #118: six pictures children misread were swapped (😂 → 😆, 🧑🏿‍🎤 → 🎤, 🧔🏿 → 👨🏿‍🍼, 😫 → 🥱, 🐛 → 🪱, 👋🏿 → 🤝🏿)
SWAP = {'verb_to-laugh': '😆', 'verb_to-sing': '🎤', 'fam_father': '👨\U0001F3FF\u200d🍼', 'adj_tired': '🥱',
        'ani_worm': '🪱', 'verb_to-greet': '🤝\U0001F3FF'}

def test_swapped_pictures_118(page):
    r = page.evaluate("""(ids)=>{const sh=sharedPics(), same=id=>KIND.w.filter(x=>x.picOk&&x.pic===I(id).pic&&luoOf(x)&&luoOf(x)!==luoOf(I(id))).map(x=>x.id);
      return {pic:Object.fromEntries(ids.map(id=>[id,I(id).pic])), friend:I('fam_friend').pic, toned:tone('🧑\u200d🤝\u200d🧑'),
        baba:kidPic(I('fam_father'),sh), beard:I('bod_beard').pic, laugh:same('verb_to-laugh'), sing:same('verb_to-sing'),
        father:same('fam_father'), greet:same('verb_to-greet'), luo:ids.map(id=>luoOf(I(id)))}}""", list(SWAP))
    assert r['pic'] == SWAP, r['pic']
    assert r['friend'] == r['toned'] == '🧑🏿\u200d🤝\u200d🧑🏿'        # 🤝 is not a skin-tone base: friend keeps both tones
    assert r['baba'] and r['beard'] == '🧔🏿'                          # baba is a clear picture again; beard keeps 🧔🏿 (#75)
    assert r['laugh'] == r['sing'] == r['father'] == r['greet'] == [], r
    assert r['luo'] == ['nyiero', 'wer', 'baba', 'ol', 'kudni', 'moso']   # only the pictures changed
