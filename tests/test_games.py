"""Play tab (issue #23): memory and two-player games follow the same rule as the review (#20, canDo):
   pictures and sound before reading, Dholuo text only with known letters, English text from stage C on.
   Only words the child has met; dialogues, stories and typing stay locked until their course stage."""

# a profile with some letters passed and the given words met (in p.prog); then the Play tab
SETUP = """([start, letters, words]) => {ctx={av:'🦁'};mkP('en',start);const p=P();
  (letters==='all'?LIT_SEQ:letters).forEach(l=>p.stars[PATH.find(u=>u.kind==='LT'&&u.l===l).id]=3);
  const ids=words==='A'?[].concat(...PATH.filter(u=>u.stage==='A'&&u.kind==='L').map(u=>u.ids)):words==='many'?KIND.w.slice(0,300).map(it=>it.id):[];
  ids.forEach(id=>p.prog[id]={b:0,d:dayN()+5});save();go('games')}"""
# what an element shows, with each picture file (#59: <img class="emo" data-e="🐐">) read as its emoji
PT = """const pt=el=>{const sw=[...el.querySelectorAll('img.emo')].map(i=>{const t=document.createTextNode(i.dataset.e);i.replaceWith(t);return [i,t]});
  const s=el.innerText.trim();sw.forEach(([i,t])=>t.replaceWith(i));return s};"""
# every card face up, then what each card shows
MEMORY = """()=>{""" + PT + """go('memory',{});if(!ctx.cards)return null;ctx.cards.forEach(c=>ctx.matched.add(c.id));render();
  return {lv:ctx.lv,cards:ctx.cards.map((c,i)=>({t:c.t,pic:c.w.pic,luo:luoOf(c.w),en:c.w.en,met:!!P().prog[c.w.id],
    read:LG(luoOf(c.w)).every(g=>canDo(P()).K.has(g)),txt:pt(document.querySelectorAll('#app .mc')[i]),
    img:document.querySelectorAll('#app .mc')[i].querySelectorAll('img.emo').length}))}}"""
DUEL = """()=>{""" + PT + """go('duel',{});const k=ctx.turn,it=ctx.it,opts=[...document.querySelectorAll('.dside')].reverse().map(s=>[...s.querySelectorAll('.opt')]);   // by player: the top side (flipped) is player 1
  return {lv:ctx.lv,turn:k,met:ctx.pool.every(x=>!!P().prog[x.id]),spk:document.querySelectorAll('.dq .bigspk').length,
    q:[...document.querySelectorAll('.dq')].map(d=>d.innerText.trim()),luo:luoOf(it),read:LG(luoOf(it)).every(g=>canDo(P()).K.has(g)),
    pics:ctx.opts.map(o=>qtyOf(o)?'':o.pic),   // number words show dots before the digits are taught (#26): no text
    opt:opts.map(a=>a.map(b=>pt(b))),img:opts.map(a=>a.map(b=>b.querySelectorAll('img.emo').length)),off:opts.map(a=>a.every(b=>b.disabled))}}"""

# The app draws the open view once more 0.8 s after it has started (the end of init() in app_views.js: by then the
# device's voices are known). The `page` fixture waits 0.5 s, so that redraw comes while a test is at work: a tap can
# land in the moment the tiles are replaced ("Element is not visible", about 1 run in 20, #284). Wait for the redraw;
# if it is over already (nothing is drawn within 1.5 s), go on.
REDRAWN = """()=>new Promise(r=>{const o=render,t=setTimeout(()=>{render=o;r(0)},1500);
  render=function(){render=o;const x=o.apply(this,arguments);clearTimeout(t);r(1);return x}})"""

def tiles(page):
    return page.evaluate("()=>Object.fromEntries([...document.querySelectorAll('#app .tile')].map(b=>[b.dataset.g,{on:!b.disabled,e:b.querySelector('.e').innerText}]))")

def test_stage_a_child_plays_with_pictures_and_sound_only(page):
    page.evaluate(SETUP, ['A', [], 'A'])
    page.evaluate(REDRAWN)                                        # the three taps below must not meet the app's second draw (#284)
    t = tiles(page)
    assert t['memory']['on'] and t['duel']['on']
    for g in ['D', 'ST', 'T']:                                    # locked like lessons on the path, not hidden
        assert not t[g]['on'] and t[g]['e'] == '🔒', g
        page.click('#app .tile[data-g=%s]' % g, force=True); page.wait_for_timeout(100)
        assert page.evaluate("()=>view") == 'games'
    m = page.evaluate(MEMORY)
    assert m['lv'] == 'hear' and len(m['cards']) == 12 and all(c['met'] for c in m['cards'])
    assert all(c['txt'] == c['pic'] for c in m['cards'])          # picture ↔ the same picture, no word written
    assert all(c['img'] for c in m['cards'] if not c['pic'].isdigit())   # shown as picture files (#59)
    d = page.evaluate(DUEL)
    assert d['lv'] == 'hear' and d['met'] and d['spk'] == 2 and d['q'] == ['🔊', '🔊']
    assert d['opt'][0] == d['opt'][1] and sorted(d['opt'][0]) == sorted(d['pics'])   # only pictures to tap
    assert sum(d['img'][0]) >= len([p for p in d['pics'] if p and not p.isdigit()])   # as picture files (#59; number words may all be dots)
    assert d['off'][1 - d['turn']] and not d['off'][d['turn']]    # the players take turns
    assert not any(d['luo'] in ''.join(q) for q in d['q'])
    # the waiting player cannot score; a right tap by the player whose turn it is does
    r = page.evaluate("""()=>{const k=ctx.turn,i=ctx.opts.findIndex(o=>o.id===ctx.it.id);duelTap(1-k,i);const a=ctx.score.slice();duelTap(k,i);return [k,a,ctx.score]}""")
    assert r[1] == [0, 0] and r[2][r[0]] == 1
    assert page.errors == [], page.errors

def test_too_few_known_words_lock_the_games(page):
    page.evaluate(SETUP, ['A', [], 'none'])
    t = tiles(page)
    assert not t['memory']['on'] and not t['duel']['on'] and t['memory']['e'] == '🔒' and t['duel']['e'] == '🔒'
    assert page.evaluate(MEMORY) is None and page.inner_text('#app .card .pic') == '🔒'
    page.evaluate("()=>go('duel',{})"); page.wait_for_timeout(100)
    assert page.locator('.dmid button').count() == 1 and page.locator('.dside .opt').count() == 0
    # no voice: the duel (played by ear) stays locked, memory (pictures) is open
    page.evaluate(SETUP, ['A', [], 'A']); page.evaluate("()=>{S.set.entts=false;go('games')}")
    t = tiles(page)
    assert t['memory']['on'] and not t['duel']['on']
    assert page.errors == [], page.errors

def test_stage_b_child_reads_only_dholuo_it_knows(page):
    page.evaluate(SETUP, ['B', ['a', 'm', 'o', 't', 'i', 'k', 'u', 'n', 'l', 'e', 'p', 'r'], 'many'])
    m = page.evaluate(MEMORY)
    assert m['lv'] == 'read'
    for c in m['cards']:
        assert c['met'] and c['read'] and c['txt'] == (c['pic'] if c['t'] == 'a' else c['luo'])   # picture ↔ Dholuo word
    d = page.evaluate(DUEL)
    assert d['lv'] == 'read' and d['met'] and d['read'] and d['q'] == [d['luo'], d['luo']] and d['turn'] == -1
    assert sorted(d['opt'][0]) == sorted(d['pics']) and not any(d['off'])
    page.evaluate("()=>go('games')"); t = tiles(page)
    assert not t['D']['on'] and not t['ST']['on'] and not t['T']['on']
    # all Dholuo letters passed, B2 not yet: still no English text
    page.evaluate(SETUP, ['B', 'all', 'many'])
    assert page.evaluate(MEMORY)['lv'] == 'read' and page.evaluate(DUEL)['lv'] == 'read'
    assert page.errors == [], page.errors

def test_stage_c_child_plays_as_before(page):
    page.evaluate(SETUP, ['C', [], 'many'])
    m = page.evaluate(MEMORY)
    assert m['lv'] == 'en'
    for c in m['cards']:
        assert c['txt'] == (c['pic'] + '\n' + c['luo'] if c['t'] == 'a' else c['en']), c
    d = page.evaluate(DUEL)
    assert d['lv'] == 'en' and d['turn'] == -1 and d['spk'] == 0 and all(d['luo'] in q for q in d['q'])
    # dialogues, stories and typing open once their stage is reached
    page.evaluate("()=>{const p=P();PATH.forEach(u=>p.stars[u.id]=3);go('games')}")
    t = tiles(page)
    assert all(t[g]['on'] for g in ['memory', 'duel', 'D', 'ST', 'T'])
    page.click('#app .tile[data-g=D]'); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'list'
    assert page.errors == [], page.errors
