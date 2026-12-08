"""#136: the recording week. A recording plan in blocks (Helpers → Record → 📋 Plan, Dholuo only), a quick check of one's
   own clip right after recording (Web Audio, the server's rules and numbers from tools/check.json) and the new clip
   playing back once by itself (a tap stops it). Test clips are made in the browser (OfflineAudioContext → WAV), no files."""
import json, pathlib, sys
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import merge_contributions as M

HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('recorder',{lang:'luo'})}"
FIRST = ['Sounds', 'Instructions', 'Listening words', 'Reading words', 'Booklets']
# then one block per later stage of the path (#179); what is left of stage B (num_zero, from its digits lesson) joins “Reading words”
NAMES = FIRST + ['English letters', 'First words', 'Talk', 'Sentences', 'School and world', 'Computer', 'Treasure of words']

# a 1.6 s WAV made in the browser: silent, quiet, short (0.1 s), normal (1 s) or clipped (1 s, twice full scale)
CLIP = """async kind=>{const sr=48000, oc=new OfflineAudioContext(1, sr*1.6, sr);
  if(kind!=='silent'){const o=oc.createOscillator(), g=oc.createGain(); o.frequency.value=220;
    g.gain.value=kind==='clipped'?2:kind==='quiet'?0.005:0.25; o.connect(g).connect(oc.destination); o.start(0.3); o.stop(kind==='short'?0.4:1.3);}
  const d=(await oc.startRendering()).getChannelData(0), n=d.length, ab=new ArrayBuffer(44+n*2), v=new DataView(ab);
  const w=(o,s)=>{for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i))};
  w(0,'RIFF');v.setUint32(4,36+n*2,true);w(8,'WAVE');w(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
  v.setUint32(24,sr,true);v.setUint32(28,sr*2,true);v.setUint16(32,2,true);v.setUint16(34,16,true);w(36,'data');v.setUint32(40,n*2,true);
  for(let i=0;i<n;i++)v.setInt16(44+i*2,Math.max(-32768,Math.min(32767,Math.round(d[i]*32768))),true);
  window.CLIPBLOB=new Blob([ab],{type:'audio/wav'});}"""
# what the recorder holds after "■ Stop" (startRec without a microphone), then the quick check
PENDING = """async id=>{rec={id,lang:'luo',state:'pending',blob:CLIPBLOB,fromQueue:true,discard:false,timer:null,
  mr:{state:'inactive',stop(){}},stream:{getTracks:()=>[]}};render();await recCheck(rec);}"""

def rows(page):
    return page.eval_on_selector_all('.prow', "els=>els.map(e=>[e.querySelector('.pn').firstChild.textContent.trim(), e.querySelector('b').textContent, e.classList.contains('ok')])")

def test_plan_blocks_in_order_counts_continue_and_done(page):
    page.evaluate(HELPER); page.wait_for_timeout(200)
    assert page.locator('#app .chip').nth(2).inner_text() == '📋 Plan' and page.evaluate("()=>ctx.sc") == 'plan'   # first chip, the default for Dholuo
    B = page.evaluate("()=>planBlocks().B.map(b=>[b.en,b.items.length,b.items.map(i=>i.id)])")
    assert [b[0] for b in B] == NAMES
    assert [r[0] for r in rows(page)] == [f'{i + 1} · {n}' for i, n in enumerate(NAMES)]
    assert all(r[1] == f'0 / {b[1]}' and not r[2] for r, b in zip(rows(page), B))
    ids = [i for b in B for i in b[2]]
    assert len(ids) == len(set(ids))                                           # every entry in one block only
    assert B[0][2] == page.evaluate("()=>KIND.syl.map(i=>i.id)") and B[0][1] == 115
    assert B[1][2][:5] == ['ins_animal', 'ins_name', 'ins_way_new', 'ins_way_read', 'ins_way_luo'] and B[1][1] == page.evaluate("()=>KIND.ins.length")
    stA = page.evaluate("()=>PATH.filter(u=>u.stage==='A').flatMap(u=>u.ids).filter(id=>luoOf(I(id)))")
    assert B[2][2] == stA                                                      # first words: stage A, in lesson order
    kw = [k for k in page.evaluate("()=>LIT_SEQ.map(l=>KEYW[l]).filter(id=>id&&luoOf(I(id)))") if k not in stA]
    assert kw and [i for i in B[3][2] if i in kw] == kw                        # reading words: the key words of stage B, in letter order
    assert all(i.startswith('bk_') for i in B[4][2])
    # recorded on this device or published: counted per block in one pass
    page.evaluate("()=>{KIND.syl.forEach(i=>haveLocal.add(i.id+'|luo'));haveLocal.add('ins_animal|en');hosted.luo={ins_animal:'m4a:1',[planBlocks().B[2].items[3].id]:'m4a:2'};render()}")
    r = rows(page)
    assert r[0] == ['1 · Sounds', '115 / 115', True] and page.inner_text('.prow.ok .pk') == '✓'
    assert r[1][1] == f'1 / {B[1][1]}' and not r[1][2] and r[2][1] == f'1 / {B[2][1]}'   # the English recording of ins_animal does not count
    # ▶ Continue: the first unrecorded entry of the first unfinished block
    page.click('.pgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[ctx.blk, ctx.list[ctx.i].id]") == [1, 'ins_name']
    assert f'Block 2 · 🗣️ Instructions · 1 / {B[1][1]}' in page.inner_text('#app .ptop')
    assert page.locator('#app .recline >> text=✎ Write the Dholuo').count() == 1     # no Dholuo yet: write it first (#135)
    # back (key or ‹ Plan) returns to the plan
    page.evaluate("()=>backTarget()()"); page.wait_for_timeout(100)
    assert page.evaluate("()=>[view, ctx.sc, ctx.blk]") == ['recorder', 'plan', None]
    # a finished block: "Block done", what is not sent yet (#174: nothing on this device here, so “✓ Sent”), on to the next block
    page.click('.prow >> nth=0'); page.wait_for_timeout(300)
    t = page.inner_text('#app')
    assert 'Block done – Erokamano!' in t and 'Block 2 · Instructions' in t
    assert '✓ Sent' in t and '📤 Send now' not in t and 'backup' not in t

def test_plan_one_block_per_stage_in_path_order(page):         # #179: no block of 1,261 without a visible end
    B = page.evaluate("()=>planBlocks().B.map(b=>({e:b.e,en:b.en,st:b.st||null,ids:b.items.map(i=>i.id)}))")
    assert [b['en'] for b in B[:5]] == FIRST and not any(b['st'] for b in B[:5])
    later, path = B[5:], page.evaluate("()=>[...new Set(PATH.map(u=>u.stage))]")
    sts = [b['st'] for b in later if b['st']]
    assert len(sts) == len(set(sts)) and sts == [s for s in path if s in sts]  # path order, no stage twice
    assert sts == ['B2', 'C', 'D', 'E', 'F', 'G', 'H']                          # A and B have their blocks among the first five
    assert len({b['en'] for b in B}) == len(B)                                 # no two blocks share a name
    stages = page.evaluate("()=>Object.fromEntries(ALL_STAGES.map(s=>[s.id,[s.e,s.en]]))")
    assert all([b['e'], b['en']] == stages[b['st']] for b in later if b['st'])  # the stage's sign and English name
    assert all(b['st'] for b in later[:-1]) and (later[-1]['st'] or later[-1]['en'] == 'Everything else')
    # every entry in one block only, and together exactly the entries of the plan before #179
    ids = [i for b in B for i in b['ids']]
    assert len(ids) == len(set(ids))
    first = [i for b in B[:5] for i in b['ids']]
    before = first + page.evaluate("f=>{f=new Set(f);return lessonOrder('luo').filter(i=>!f.has(i.id)&&luoOf(i)).map(i=>i.id)}", first)
    assert sorted(ids) == sorted(before)
    # an entry's stage: never later than the first unit that lists it (it may come earlier: a key word, a digit, a story question)
    rank = {s: k for k, s in enumerate(path)}
    unit = page.evaluate("()=>{const m={};PATH.forEach(u=>(u.ids||[]).forEach(id=>{if(!(id in m))m[id]=u.stage}));return m}")
    assert all(rank[b['st']] <= rank[unit[i]] for b in later if b['st'] for i in b['ids'] if i in unit)
    assert B[3]['ids'][-1] == 'num_zero' and not any('num_zero' in b['ids'] for b in later)   # digits lesson of stage B: no block of one word, it closes “Reading words”
    # ▶ Continue opens the first block not finished, also among the new ones
    page.evaluate(HELPER); page.wait_for_timeout(200)
    page.evaluate("()=>{const B=planBlocks().B;B.slice(0,6).forEach(b=>b.items.forEach(i=>haveLocal.add(i.id+'|luo')));"
                  "B[6].items.slice(0,3).forEach(i=>haveLocal.add(i.id+'|luo'));hosted.luo={[B[6].items[3].id]:'m4a:1'};render()}")
    r = rows(page)
    assert all(x[2] for x in r[:6]) and r[6][1] == f"4 / {len(B[6]['ids'])}" and not r[6][2]
    page.click('.pgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[ctx.blk, ctx.list[ctx.i].id]") == [6, B[6]['ids'][4]]
    assert f"Block 7 · {B[6]['e']} {B[6]['en']} · 4 / {len(B[6]['ids'])}" in page.inner_text('#app .ptop')

def test_plan_without_instructions_and_not_for_english(page):
    page.evaluate("""()=>{KIND.ins.forEach(i=>delete ITEMS[i.id]);KIND.ins=[];planMemo=null}""")
    page.evaluate(HELPER); page.wait_for_timeout(200)
    assert [r[0] for r in rows(page)] == [f'{i + 1} · {n}' for i, n in enumerate(n for n in NAMES if n != 'Instructions')]
    page.evaluate("()=>go('recorder',{lang:'en'})"); page.wait_for_timeout(100)
    assert page.locator('#app .chip', has_text='Plan').count() == 0 and page.evaluate("()=>ctx.sc") == 'path'
    page.evaluate("()=>go('recorder',{lang:'en',sc:'plan'})"); page.wait_for_timeout(100)
    assert page.evaluate("()=>ctx.sc") == 'path' and page.locator('.prow').count() == 0   # English helpers keep "In lesson order"

def test_plan_is_quick_on_a_slow_device(page):
    page.evaluate(HELPER); page.wait_for_timeout(200)
    page.evaluate("()=>{lessonOrder('luo').forEach((it,i)=>{if(i%2)haveLocal.add(it.id+'|luo')})}")
    cdp = page.context.new_cdp_session(page); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    ms = page.evaluate("()=>{render();const t=[];for(let k=0;k<5;k++){const a=performance.now();render();t.push(performance.now()-a)}return t.sort((x,y)=>x-y)[2]}")
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    assert ms < 150, ms

@pytest.mark.parametrize('kind,line', [('silent', '⚠ Very quiet – record again?'), ('short', '⚠ Cut off? Record again?'),
                                       ('clipped', '⚠ Distorted – record again?'), ('normal', None)])
def test_quick_check_after_recording(page, kind, line):
    page.evaluate(HELPER); page.wait_for_timeout(200)
    page.click('.pgo'); page.wait_for_timeout(100)                             # block 1, the first sound
    page.evaluate(CLIP, kind); page.evaluate(PENDING, 'syl_a'); page.wait_for_timeout(100)
    if line is None:                                                           # a good clip: nothing extra
        assert page.locator('.recwarn').count() == 0 and page.locator('.keepany').count() == 0
        assert page.locator('#app .recmain button.btn.recbig', has_text='✓ Keep').count() == 1   # the big main button since #177
        return
    assert page.inner_text('.recwarn') == line
    again = page.locator('#app .recline button', has_text='↻ Again')
    assert 'sm' not in again.get_attribute('class') and page.locator('#app .recline button', has_text='✓ Keep').count() == 0
    color = page.eval_on_selector('.recwarn', "e=>getComputedStyle(e).color")
    assert color == 'rgb(43, 42, 38)'                                          # never red: ink on a soft orange
    page.click('.keepany'); page.wait_for_timeout(300)                         # "Keep anyway" keeps it and goes on
    assert page.evaluate("()=>[haveLocal.has('syl_a|luo'), rec, ctx.list[ctx.i].id]") == [True, None, 'syl_e']
    assert page.locator('.recwarn').count() == 0

def test_quick_check_rules_and_numbers_are_the_servers(page):
    want = {k: v for k, v in json.loads((ROOT / 'tools' / 'check.json').read_text()).items() if k != 'about'}
    assert page.evaluate("()=>CHECK") == want                                  # build.py injects the one file
    assert all(M.CHECK[k] == v for k, v in want.items())                       # the server reads the same file
    assert (M.LETTER_IDS, M.WORD_IDS) == (tuple(want['letterIds']), set(want['wordIds']))
    words = M.word_codes(M.ROOT)
    for m in [{'peak': -40.0, 'clip': 0.0, 'dur': 1.0}, {'peak': -6.0, 'clip': 0.0, 'dur': 0.1}, {'peak': -6.0, 'clip': 0.01, 'dur': 1.0},
              {'peak': -6.0, 'clip': 0.0, 'dur': 5.0}, {'peak': -6.0, 'clip': 0.0, 'dur': 9.0}, {'peak': -6.0, 'clip': 0.0, 'dur': 25.0}]:
        for item in ['syl_ma', 'ani_dog', 'pl_dogs', 'bk_b01_0', 'ins_meet', 'd1_0']:
            assert page.evaluate("([m,id])=>clipFlags(m,id)", [m, item]) == M.audio_flags(m, item, words), (m, item)
    # a clip Web Audio cannot decode: no hint, as before
    assert page.evaluate("async()=>clipMeasure(new Blob(['not audio'],{type:'audio/webm'}))") is None

def test_own_clip_plays_back_by_itself_and_a_tap_stops_it(page):
    page.evaluate("""()=>{window.FA=[];window.Audio=class{constructor(u){this.src=u;this.paused=true;FA.push(this)}
      play(){this.paused=false;return Promise.resolve()} pause(){this.paused=true}}}""")
    page.evaluate(HELPER); page.wait_for_timeout(200); page.click('.pgo'); page.wait_for_timeout(100)
    page.click('#app .recline >> text=● Record'); page.wait_for_timeout(900)
    assert page.evaluate("()=>FA.length") == 0
    page.click('#app .recline >> text=■ Stop'); page.wait_for_timeout(600)
    assert page.evaluate("()=>[FA.length, FA[0].paused, rec.state]") == [1, False, 'pending']   # plays once by itself
    page.click('#app .ptop'); page.wait_for_timeout(100)                       # a tap anywhere stops it
    assert page.evaluate("()=>[FA.length, FA[0].paused, recAuto]") == [1, True, None]
    page.click('#app .recline >> text=▶ Listen'); page.wait_for_timeout(100)   # listening again still works
    assert page.evaluate("()=>[FA.length, FA[1].paused]") == [2, False]
    page.evaluate("()=>cancelRec()")
