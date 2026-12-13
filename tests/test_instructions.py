"""Issue #135: spoken instructions. One item `ins_<key>` per start screen and kind of exercise (src/data_ins.js), English
only until the Dholuo super-helper writes the Dholuo. The first time a kind of exercise appears in a session its line is
played once in the child's home language (dir 'en': the Dholuo recording only); dir 'luo' (#302): nothing by itself, the
hint symbol plays English (recording or device voice); the hint symbol plays it again; a tap stops it; the task's own sound waits for it. Recorder scope “Instructions”
(the count in the helper area was removed by #312), 🔊 on the start screens. #22: the profile steps play their Dholuo line by themselves; a tap on
a way-in card speaks and marks it, ▶ chooses."""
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
    assert all(x[1] and x[1][-1] in '.?!' for x in r) and all(x[2] == '' for x in r), r
    # the start screens and every kind of exercise the course builds have a line
    for k in ['animal', 'name', 'way_new', 'way_read', 'way_luo', 'check', 'book_done']:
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


def test_no_dholuo_recording_is_silent_learners_of_dholuo_hear_english_on_a_tap(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(TWO); page.wait_for_timeout(200)
    log = page.evaluate("()=>LOG")
    assert not any(x.startswith('ins_') or 'Tap the picture' in x for x in log), log
    assert page.evaluate("()=>insNow") is None and page.locator('.sxtop button.hint').count() == 0 and page.locator('.sxtop span.hint').count() == 1
    page.evaluate("()=>quitSession()")
    # a learner of Dholuo (#302: nothing by itself on that path) hears the English line (device voice here) only after a
    # tap on the hint symbol, never a Dholuo one
    page.evaluate(KID, 'luo'); page.evaluate(SPY)
    for k in ['ani_dog|luo', 'ani_cat|luo']: page.evaluate(REC, k)                     # the words have a Dholuo voice: a>p
    page.evaluate(TWO); page.wait_for_timeout(300)
    assert not any(x.startswith('tts:') for x in page.evaluate("()=>LOG")), page.evaluate("()=>LOG")
    assert page.locator('.sxtop button.hint').count() == 1
    page.click('.sxtop .hint'); page.wait_for_timeout(200)
    log = page.evaluate("()=>LOG")
    assert [x for x in log if x.startswith('tts:')] == ['tts:Tap the picture you hear.'], log
    assert 'ins_tap_pic|luo' not in log


def test_learners_of_dholuo_hear_no_instruction_by_itself(page):
    """#302 (decided by Philipp, 11 Dec 2026): on the path English → Dholuo (dir 'luo') no instruction plays when a task
    opens, also with an English recording; the task's own sound starts at once; a tap on the hint plays the line once."""
    page.evaluate(KID, 'luo'); page.evaluate(SPY)
    for k in ['ani_dog|luo', 'ani_cat|luo', 'ins_tap_pic|en']: page.evaluate(REC, k)
    page.evaluate(TWO); page.wait_for_timeout(300)
    log = page.evaluate("()=>LOG")
    assert not any(x.startswith('ins_') or x.startswith('tts:') for x in log), log   # before #302: ins_tap_pic|en
    assert log[:2] == ['ani_dog|luo', 'play'], log                                    # the word, with nothing before it
    assert page.evaluate("()=>insNow") is None
    page.evaluate("()=>{LOG.length=0}"); page.click('.sxtop .hint'); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG") == ['ins_tap_pic|en', 'play'] and page.evaluate("()=>!!insNow")
    page.evaluate("()=>quitSession()"); assert page.evaluate("()=>insNow") is None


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
    # #312 (decided by Philipp, 12 Dec 2026): the line “🗣️ Instructions: N of n in Dholuo …” left the Helpers page on
    # purpose (the same list is in the recorder and the plan), so this test no longer reads `.insinfo`: not a weaker test
    page.evaluate("()=>{helper=true;go('helper',{more:1})}"); page.wait_for_timeout(100)
    n = page.evaluate("()=>KIND.ins.length")
    assert page.locator('.insinfo').count() == 0 and 'Instructions:' not in page.inner_text('#app')
    page.evaluate(REC, 'ins_meet|luo')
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


def test_start_screen_speakers_and_way_cards_speak_and_mark(page):
    """#135: 🔊 on the animal and name steps. #22 (decided by Philipp): a tap on a way-in card plays its line (Dholuo
    recording, then English) and only marks the card; ▶ makes the profile with the marked way. (Until #22 the 🔊 was a
    span inside each card and a tap on the card made the profile at once.)"""
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}"); page.evaluate(SPY)
    page.click('.av.new'); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG") == []                       # no Dholuo recording: nothing by itself, no device voice
    page.click('#app h2 .insb'); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG") == ['tts:Choose your animal.']
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG") == ['tts:Choose your animal.']
    page.click('#app h2 .insb'); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG")[-1] == 'tts:Write your name if you like. Or tap the arrow.'   # #313
    page.fill('#pname', 'Kid'); page.click('#app .go'); page.wait_for_timeout(200)
    page.evaluate("()=>{LOG.length=0}")
    assert page.locator('.starts button').count() == 3 and page.locator('.starts .insb').count() == 0   # the whole card speaks
    marked = "()=>[...document.querySelectorAll('.starts button')].map(b=>b.classList.contains('on')+'/'+b.getAttribute('aria-pressed'))"
    assert page.evaluate(marked) == ['true/true', 'false/false', 'false/false']                         # 🐣 Achako marked first
    page.evaluate(REC, 'ins_way_read|luo'); page.wait_for_timeout(900)                                  # the cards take taps 0.8 s after the step appears (#313)
    page.click('.starts button >> nth=1'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, S.profiles.length]") == ['newp', 0]                                # no profile yet
    assert page.evaluate(marked) == ['false/false', 'true/true', 'false/false']                         # only 📖 marked
    assert page.evaluate("()=>LOG")[:2] == ['ins_way_read|luo', 'play']                                 # Dholuo first …
    page.evaluate("()=>FAKE[FAKE.length-1].onended()"); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG")[-1] == 'tts:I can read: start with words.'                          # … then English
    page.evaluate("()=>render()"); assert page.evaluate(marked)[1] == 'true/true'                      # a re-render keeps the mark
    page.click('.starts button >> nth=2'); page.wait_for_timeout(100)
    assert page.evaluate("()=>LOG")[-1] == 'tts:I speak English and want to learn Dholuo.'
    assert page.evaluate(marked) == ['false/false', 'false/false', 'true/true']
    page.click('.starts button >> nth=1'); page.wait_for_timeout(100)
    # ‹ back to the name step and on again: the name and the mark are kept
    page.click('#app .small-link'); page.wait_for_timeout(100)
    assert page.input_value('#pname') == 'Kid'
    page.click('#app .go'); page.wait_for_timeout(100)
    assert page.evaluate(marked)[1] == 'true/true' and page.evaluate("()=>S.profiles.length") == 0
    page.click('#app .go'); page.wait_for_timeout(200)                                                  # ▶ chooses
    assert page.evaluate("()=>[view, S.profiles.length, P().dir, P().start, P().name]") == ['home', 1, 'en', 'C', 'Kid']
    assert page.errors == [], page.errors


def test_go_without_a_tap_makes_an_achako_profile(page):
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:1})}"); page.wait_for_timeout(100)
    page.locator('#app .avs .av').first.click(); page.fill('#pname', 'Ann'); page.click('#app .go'); page.wait_for_timeout(100)
    page.click('#app .go'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, S.profiles.length, P().dir, P().start]") == ['home', 1, 'en', 'A']
    assert page.errors == [], page.errors


def test_start_steps_play_their_dholuo_line_once_by_themselves(page):
    """#22: the animal, name and way-in steps play their line once by themselves, only the Dholuo recording (never the
    device voice: the child's language is not known yet); not again on a re-render or after ‹; a tap stops it.
    #313 (replaces “▶ with an empty name stays and plays ins_name” of #132/#22): ▶ with an empty name plays nothing of
    its own and goes on to the ways in. #214 (decided by Philipp, 8 Dec 2026; replaces “the way-in step plays the
    three cards' lines in order” of #22): the way-in step plays only the line of the marked card, on arrival 🐣."""
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}"); page.evaluate(SPY)
    for k in ['ins_animal|luo', 'ins_name|luo', 'ins_way_new|luo', 'ins_way_read|luo', 'ins_way_luo|luo']:
        page.evaluate(REC, k)
    log = lambda: page.evaluate("()=>LOG")
    page.click('.av.new'); page.wait_for_timeout(200)
    assert log() == ['ins_animal|luo', 'play']
    page.evaluate("()=>render()"); page.wait_for_timeout(200)
    assert log() == ['ins_animal|luo', 'play']                                    # once per step: not on a re-render
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(200)       # the tap stops the line
    assert page.evaluate("()=>FAKE[0].paused") is True
    assert log()[2:] == ['ins_name|luo', 'play']
    page.evaluate("()=>render()"); page.wait_for_timeout(200); assert len(log()) == 4
    # ▶ with an empty name (#313): no ins_name, on to the ways in, where only the marked card's line plays: 🐣
    page.click('#app .go'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, ctx.step, !!document.getElementById('namehint')]") == ['newp', 3, False]
    assert log()[4:] == ['ins_way_new|luo', 'play']
    page.evaluate("()=>FAKE[FAKE.length-1].onended()"); page.wait_for_timeout(300)
    assert log()[4:] == ['ins_way_new|luo', 'play'] and page.evaluate("()=>insNow") is None   # nothing follows
    page.evaluate("()=>render()"); page.wait_for_timeout(200)
    page.click('#app .small-link'); page.wait_for_timeout(200)                    # ‹ to the name step and on again
    page.fill('#pname', 'Kid'); page.click('#app .go'); page.wait_for_timeout(200)
    assert len(log()) == 6 and not any(x.startswith('tts:') for x in log()), log()
    assert page.evaluate("()=>S.profiles.length") == 0
    # a new visit of the profile screen plays again
    page.evaluate("()=>{LOG.length=0;go('who')}"); page.click('.av.new'); page.wait_for_timeout(200)
    assert log() == ['ins_animal|luo', 'play']
    assert page.errors == [], page.errors


def test_way_in_step_is_silent_without_the_marked_cards_recording(page):
    """#214: with Dholuo recordings of 📖 and 🔁 only, the way-in step plays nothing by itself (🐣 is marked, it has none);
    a tap on 📖 still plays its line and marks it."""
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:2,av:'🦁',ring:0})}"); page.evaluate(SPY)
    for k in ['ins_way_read|luo', 'ins_way_luo|luo']:
        page.evaluate(REC, k)
    page.fill('#pname', 'Kid'); page.click('#app .go'); page.wait_for_timeout(300)
    assert page.locator('.starts button').count() == 3 and page.evaluate("()=>LOG") == []
    page.wait_for_timeout(700)                                                    # the cards take taps 0.8 s after the step appears (#313)
    page.click('.starts button >> nth=1'); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG")[:2] == ['ins_way_read|luo', 'play']
    assert page.evaluate("()=>ctx.way") == 1 and page.evaluate("()=>S.profiles.length") == 0
    assert page.errors == [], page.errors


def test_start_steps_without_dholuo_recordings_are_silent(page):
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}"); page.evaluate(SPY)
    page.evaluate(REC, 'ins_animal|en')                                           # an English recording does not play by itself
    page.click('.av.new'); page.wait_for_timeout(200)
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(200)
    page.click('#app .go'); page.wait_for_timeout(200)                            # ▶ with an empty name goes on (#313)
    assert page.locator('.starts button').count() == 3 and page.evaluate("()=>LOG") == []
    assert page.errors == [], page.errors


def test_start_cards_fit_320(browser, app_url):
    from conftest import open_page
    c, page = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:3,av:'🦁',ring:0,name:'Kid'})}"); page.wait_for_timeout(100)
    r = page.evaluate("""()=>{const bs=[...document.querySelectorAll('.starts button')].map(b=>b.getBoundingClientRect()),
      g=document.querySelector('#app .go').getBoundingClientRect(), k=document.querySelector('#app .small-link').getBoundingClientRect();
      return [bs.every(b=>b.left>=0&&b.right<=innerWidth), g.left>=0&&g.right<=innerWidth, g.top>=bs[2].bottom, k.top>=g.bottom,
        document.documentElement.scrollWidth<=innerWidth]}""")
    assert r == [True] * 5, r
    assert page.errors == [], page.errors
    c.close()


def test_way_in_cards_and_go_button_show_without_scrolling_on_small_screens(browser, app_url):
    """#22: ▶ now chooses the way in, so it must be on the screen with the three cards – also on a small phone and in a
    browser tab with its address bar (360×560, 320×568), with a long name."""
    from conftest import open_page
    for w, h in ((360, 560), (320, 568)):
        c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
        page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:3,av:'🦁',ring:0,name:'Wwwwwwwwwwwwwwww'})}"); page.wait_for_timeout(100)
        r = page.evaluate("""()=>{const g=document.querySelector('#app .go').getBoundingClientRect(), b=document.querySelector('.starts button').getBoundingClientRect(),
          hd=document.querySelector('#app h2').getBoundingClientRect();
          return {go:Math.round(g.bottom), vh:innerHeight, first:b.top>=hd.bottom, wide:document.documentElement.scrollWidth<=innerWidth, name:hd.right<=innerWidth}}""")
        assert r['go'] <= r['vh'] and r['first'] and r['wide'] and r['name'], (w, h, r)
        assert page.errors == [], page.errors
        c.close()
