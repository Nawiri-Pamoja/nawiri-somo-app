"""Issue #135: spoken instructions. One item `ins_<key>` per start screen and kind of exercise (src/data_ins.js), English
only until the Dholuo super-helper writes the Dholuo. The first time a kind of exercise appears in a session its line is
played once in the child's home language (dir 'en': the Dholuo recording only; dir 'luo': English, recording or device
voice); the hint symbol plays it again; a tap stops it; the task's own sound waits for it. Recorder scope “Instructions”,
the count in the helper area, 🔊 on the start screens (does not choose the card)."""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# a fake Audio element: "plays" until the test ends it, so nothing depends on timing or on the browser's autoplay rules
SPY = """()=>{window.LOG=[]; window.FAKE=[];
  window.Audio=function(u){this.src=u; FAKE.push(this); this.play=()=>{LOG.push('play'); return Promise.resolve()}; this.pause=()=>{this.paused=true}};
  const ab=audioBlob; window.audioBlob=async(id,l)=>{LOG.push(id+'|'+l); return ab(id,l)};
  window.tts=async(t,l)=>{LOG.push('tts:'+t); return true}}"""
REC = """async(k)=>{await DB.put(k,{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:Date.now(),by:'Test'}); haveLocal.add(k)}"""
KID = """(d)=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:d,start:d==='en'?'A':'C',seeds:0,stars:{},prog:{}}];S.cur='p1';save()}"""
TWO = """()=>{const pool=['ani_dog','ani_cat','ani_cow','ani_goat','ani_chicken','ani_fish'].map(I); window.Q=[pk(pool[0],'a>p',pool,3), pk(pool[1],'a>p',pool,3)];
  startSession({id:null,en:'Test'}, Q)}"""


def keys_from_data():
    txt = (ROOT / 'src' / 'data_ins.js').read_text(encoding='utf-8')
    block = re.search(r'INS_LINES = `(.*?)`', txt, re.S).group(1)
    return [l.split('|') for l in block.strip().split('\n')]


def test_every_instruction_exists_in_english_without_invented_dholuo(page):
    lines = keys_from_data()
    assert len(lines) >= 25 and all(len(f) == 4 for f in lines), lines
    assert all(f[3] == '' for f in lines), 'never invent Dholuo: the Dholuo super-helper writes it in the app'
    assert len({f[0] for f in lines}) == len(lines)
    r = page.evaluate("""()=>(KIND.ins||[]).map(it=>[it.id, it.en, it.luo])""")
    assert sorted(x[0] for x in r) == sorted('ins_' + f[0] for f in lines)
    assert all(x[1] and x[1][-1] in '.?' for x in r) and all(x[2] == '' for x in r), r
    # the start screens and every kind of exercise the course builds have a line
    for k in ['animal', 'name', 'way_new', 'way_read', 'way_luo', 'check']:
        assert page.evaluate("(k)=>!!I('ins_'+k)", k), k
    for d in ['en', 'luo']:
        page.evaluate(KID, d)
        miss = page.evaluate("""()=>{const m=new Set(), types=new Set();
          PATH.forEach(u=>sessionFor(u).forEach(ex=>{types.add(ex.t); const k=insKey(ex); if(!k||!I('ins_'+k)) m.add(ex.t+':'+k)}));
          checkSession().forEach(ex=>{ if(ex.t!=='part'){types.add(ex.t); const k=insKey(ex); if(!k||!I('ins_'+k)) m.add(ex.t+':'+k)} });
          return [[...m], [...types]]}""")
        assert miss[0] == [], miss
        assert set(miss[1]) - {'part'} <= set(page.evaluate("()=>Object.keys(HINT)")), miss[1]
    # the hint symbols of every exercise type except the reading-check part screen
    assert page.evaluate("""()=>Object.keys(EX).filter(t=>t!=='part'&&!['meet','pick','arr','match','say','lintro','eintro','write','type','q','ch','find','blend','kb','tf','book'].includes(t))""") == []


def test_first_task_plays_the_dholuo_line_once_hint_again_tap_stops(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'ins_tap_pic|luo'); page.evaluate(TWO)
    page.wait_for_timeout(200)
    log = page.evaluate("()=>LOG")
    assert log[:2] == ['ins_tap_pic|luo', 'play'], log
    assert page.evaluate("()=>!!insNow") and not any('tts' in x for x in log), log      # the word waits for the instruction
    # a tap anywhere stops it; then the word is heard
    page.click('.sxtop .bar'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[insNow, FAKE[0].paused]") == [None, True]
    log = page.evaluate("()=>LOG"); assert any(x.startswith('tts:') for x in log), log
    # answer → the second a>p task: no instruction again
    page.evaluate("()=>{LOG.length=0}")
    page.locator('#exb .opt').nth(page.evaluate("()=>pickSt(cur()).opts.findIndex(o=>o.id===cur().it.id)")).click()
    page.wait_for_timeout(1900)
    assert page.evaluate("()=>ses.i") == 1
    assert not any(x.startswith('ins_') for x in page.evaluate("()=>LOG")), page.evaluate("()=>LOG")
    # the hint symbol is a button and plays it again
    assert page.locator('.sxtop button.hint').count() == 1
    page.click('.sxtop .hint'); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG.filter(x=>x==='ins_tap_pic|luo').length") == 1 and page.evaluate("()=>!!insNow")
    # leaving the lesson stops it
    page.evaluate("()=>quitSession()"); assert page.evaluate("()=>insNow") is None


def test_no_dholuo_recording_is_silent_learners_of_dholuo_hear_english(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(TWO); page.wait_for_timeout(200)
    log = page.evaluate("()=>LOG")
    assert not any(x.startswith('ins_') or 'Tap the picture' in x for x in log), log
    assert page.evaluate("()=>insNow") is None and page.locator('.sxtop button.hint').count() == 0 and page.locator('.sxtop span.hint').count() == 1
    page.evaluate("()=>quitSession()")
    # a child learning Dholuo hears the English line (device voice here), never a Dholuo one, then the word
    page.evaluate(KID, 'luo'); page.evaluate(SPY)
    for k in ['ani_dog|luo', 'ani_cat|luo']: page.evaluate(REC, k)                     # the words have a Dholuo voice: a>p
    page.evaluate(TWO); page.wait_for_timeout(300)
    log = page.evaluate("()=>LOG")
    tts = [x for x in log if x.startswith('tts:')]
    assert tts and tts[0] == 'tts:Tap the picture you hear.', log
    assert 'ins_tap_pic|luo' not in log and page.locator('.sxtop button.hint').count() == 1


def test_reading_check_plays_only_on_the_part_screens(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    for k in ['ins_first|luo', 'ins_check|luo']: page.evaluate(REC, k)
    page.evaluate("()=>startCheck('p1')"); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG.filter(x=>x.startsWith('ins_'))") == ['ins_first|luo']
    page.evaluate("()=>FAKE[0].onended()"); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG.filter(x=>x.startsWith('ins_'))") == ['ins_first|luo', 'ins_check|luo']
    page.evaluate("()=>{LOG.length=0}"); page.click('#exb .go'); page.wait_for_timeout(200)
    assert page.evaluate("()=>cur().kind") == 'first' and not any(x.startswith('ins_') for x in page.evaluate("()=>LOG"))
    page.evaluate("()=>quitSession()")


def test_recorder_scope_instructions_and_helper_count(page):
    page.evaluate("()=>{helper=true;go('helper')}"); page.wait_for_timeout(100)
    n = page.evaluate("()=>KIND.ins.length")
    assert f'Instructions: 0 of {n} in Dholuo' in page.inner_text('.insinfo')
    page.evaluate(REC, 'ins_meet|luo'); page.evaluate("()=>render()")
    assert f'Instructions: 1 of {n} in Dholuo' in page.inner_text('.insinfo')
    page.evaluate("()=>go('recorder',{lang:'luo'})")
    page.click('#app .chip >> text=Instructions'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[ctx.sc, ctx.list.length]") == ['ins', n - 1]
    assert 'No Dholuo yet' in page.inner_text('#app') and 'Choose your animal.' in page.inner_text('#app .card')
    assert page.locator('#app .recline button >> text=● Record').count() == 0         # nothing to record without the Dholuo text
    # the Dholuo super-helper writes the line first (the normal correction), then records it
    page.click('#app .recline >> text=✎ Write the Dholuo'); page.fill('#eluo', 'Test Dholuo'); page.click('#modal >> text=Save'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.edits.ins_animal.luo") == 'Test Dholuo'
    assert page.locator('#app .recline button >> text=● Record').count() == 1 and 'Test Dholuo' in page.inner_text('#app .card')
    # English helpers record the English text
    page.evaluate("()=>go('recorder',{lang:'en',sc:'ins'})"); page.wait_for_timeout(100)
    assert page.evaluate("()=>ctx.list.length") == n and 'Choose your animal.' in page.inner_text('#app .card .tt')


def test_start_screen_speakers_play_and_do_not_choose(page):
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}"); page.evaluate(SPY)
    page.click('.av.new'); page.wait_for_timeout(100)
    page.click('#app h2 .insb'); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG") == ['tts:Choose your animal.']
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(100)
    page.evaluate("()=>{LOG.length=0}"); page.click('#app h2 .insb'); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG") == ['tts:Write your name.']
    page.fill('#pname', 'Kid'); page.click('#app .go'); page.wait_for_timeout(100)
    assert page.locator('.starts button').count() == 3 and page.locator('.starts .insb').count() == 3
    page.evaluate(REC, 'ins_way_new|luo'); page.evaluate("()=>{LOG.length=0}")
    page.click('.starts .insb >> nth=0'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, S.profiles.length]") == ['newp', 0]
    assert page.evaluate("()=>LOG")[:2] == ['ins_way_new|luo', 'play']                 # Dholuo first …
    page.evaluate("()=>FAKE[FAKE.length-1].onended()"); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG")[-1] == 'tts:I am new: listen first, then learn to read.'   # … then English
    page.click('.starts .insb >> nth=2'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[view, S.profiles.length]") == ['newp', 0]
    # the card itself still chooses
    page.click('.starts button >> nth=2'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, P().dir]") == ['home', 'luo']


def test_start_cards_fit_320(browser, app_url):
    from conftest import open_page
    c, page = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:3,av:'🦁',ring:0,name:'Kid'})}"); page.wait_for_timeout(100)
    r = page.evaluate("""()=>[...document.querySelectorAll('.starts button')].map(b=>{const s=b.querySelector('.insb').getBoundingClientRect(),
      t=b.querySelector('small').getBoundingClientRect(), r=b.getBoundingClientRect(); return [s.right<=r.right, s.top>=r.top, t.right<=s.left || t.top>=s.bottom]})""")
    assert r == [[True, True, True]] * 3, r
    assert page.evaluate("()=>document.documentElement.scrollWidth<=innerWidth")
    assert page.errors == [], page.errors
    c.close()
