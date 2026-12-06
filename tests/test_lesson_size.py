"""Issue #34: lesson size grows along the course. Word, phrase and sentence ranges are split in buildPath() into nearly
equal lessons (C 4 items, D/E 6, F/G/H 8); a split lesson takes its choices also from the other part(s) of the old unit."""

SIZE = {'C': 4, 'D': 6, 'E': 6, 'F': 8, 'G': 8}
SCREENS = {'C': 22, 'D': 28, 'E': 28, 'F': 31, 'G': 31}          # without re-asks of wrong answers

UNITS = """()=>PATH.filter(u=>'CDEFG'.includes(u.stage)&&u.stage!=='B2'&&['W','P','S'].includes(u.kind))
  .map(u=>({id:u.id, stage:u.stage, kind:u.kind, n:u.ids.length, ids:u.ids, pool:u.pool||null}))"""


def test_lessons_have_the_size_of_their_stage(page):
    us = page.evaluate(UNITS)
    assert len(us) > 150
    for u in us:
        assert u['n'] <= SIZE[u['stage']], u
        if u['pool']:                                              # a part of a split unit
            assert u['n'] >= 3 and set(u['ids']) <= set(u['pool']), u
    ids = [u['id'] for u in us]
    assert len(ids) == len(set(ids))
    for old in ['C_W_ani_0', 'C_P_greet_0', 'D_P_class_0', 'E_PL_0', 'E_S_s1', 'F_W_go_0']:   # the first part keeps the old id
        assert old in ids, old
    assert 'C_W_ani_4' in ids and 'D_P_class_5' in ids and 'E_S_s1_6' in ids


def test_every_item_of_the_old_ranges_is_on_the_path_once(page):
    r = page.evaluate("""()=>{const out={};
      Object.entries(PATH_SPEC).forEach(([st,toks])=>{ if(!'CDEFG'.includes(st)) return; const want=[];
        toks.forEach(tok=>{const f=tok.split('|'), k=f[0];
          if(k==='W'||k==='P') want.push(...TOPICS[f[1]].ids.slice(+f[2],+f[3]));
          else if(k==='PL') want.push(...PL.slice(+f[1],+f[2]));
          else if(k==='S') want.push(...TOPICS[f[1]].ids);});
        const got=[].concat(...PATH.filter(u=>u.stage===st&&['W','P','S'].includes(u.kind)).map(u=>u.ids));
        out[st]={want, got, missing:got.filter(x=>!ITEMS[x])};});
      return out}""")
    for st, x in r.items():
        assert x['got'] == x['want'], st                           # same items, same order, each once
        assert x['missing'] == [], st                              # no item id changed


def test_lessons_are_short(page):
    """Every word, phrase and sentence lesson of C–G generated 5 times: screens without re-asks."""
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'T'}; mkP('en','C'); const out=[];
      PATH.filter(u=>'CDEFG'.includes(u.stage)&&u.stage!=='B2'&&['W','P','S'].includes(u.kind)).forEach(u=>{
        for(let i=0;i<5;i++){ const q=sessionFor(u).filter(e=>e.t!=='pick'||pickSt(e).opts.length>=2); out.push([u.id,u.stage,q.length]); }});
      view='home'; return out}""")
    long = [x for x in r if x[2] > SCREENS[x[1]]]
    assert long == [], long
    c = [x[2] for x in r if x[1] == 'C']
    assert max(c) <= 22 and min(c) >= 10, (min(c), max(c))


def test_no_solving_by_elimination(page):
    """A split lesson of C shows, over one session, at least one choice from outside the lesson; the right answer is
    always a word of the lesson."""
    r = page.evaluate("""()=>{ctx={av:'🦁',name:'T'}; mkP('en','C'); const out=[];
      PATH.filter(u=>u.stage==='C'&&u.pool&&['W','P'].includes(u.kind)).forEach(u=>{
        const own=new Set(u.ids), q=sessionFor(u).filter(e=>e.t==='pick'), outside=new Set(), wrong=[];
        q.forEach(e=>{ if(!own.has(e.it.id)) wrong.push(e.it.id); pickSt(e).opts.forEach(o=>{ if(!own.has(o.id)) outside.add(o.id); }); });
        out.push({id:u.id, picks:q.length, outside:[...outside], wrong}); });
      view='home'; return out}""")
    assert len(r) >= 20
    for u in r:
        assert u['picks'] >= 4 and u['wrong'] == [], u
        assert u['outside'], u
