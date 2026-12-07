"""Issue #176: a super-helper's own flagged recording (#78) in her own 🔔 list. An option is this device's own recording when
the recording stored here for that entry has the same time stamp (`at`). Then the row says “Your recording”, “↻ Record
again” opens the entry's sheet (a new kept recording answers the old one “not good”), and “✗ Not good” also removes the
rejected clip from the device, so the recording plan counts the entry as open again. A newer take on the device stays."""

SUP = """()=>{S.sup={key:'x',name:'Achieng',langs:['luo'],pin:'p'};S.rev={ans:{},sent:{}};helper=true;save()}"""
# her recording of syl_ma on this device (stamp T, already sent) and the flagged copy of it in the queue (option `at`)
SETUP = """async ([dev, at])=>{const T=Date.now()-100000; S.lastSend=T+dev; save();
  await DB.put('syl_ma|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:T+dev,by:'Achieng'}); haveLocal.add('syl_ma|luo');
  RECS=null; hosted={luo:{},en:{}};
  REVQ=[{q:'audio:syl_ma|luo',kind:'audio',lang:'luo',id:'syl_ma',now:false,
    opts:[{c:'eeeeeeeeeee1',by:'a super-helper',at:T+at,warn:['quiet'],url:'review/audio/e.webm'}]}];
  go('rev',{})}"""
STORED = "async ()=>{const r=await DB.get('syl_ma|luo'); return r ? r.ts : null}"


def own(page, dev=0, at=0):
    page.evaluate(SUP); page.evaluate(SETUP, [dev, at]); page.wait_for_timeout(400)


def test_her_own_clip_says_your_recording_and_has_record_again(page):
    own(page)
    t = page.inner_text('#app')
    assert 'Your recording · ' in t and 'a super-helper' not in t and '⚠ very quiet' in t
    assert 'Your own recording was marked. Listen: keep it (✓ Good) or record it again.' in t
    assert page.locator('#app .ropt button:has-text("↻ Record again")').count() == 1
    assert all(b in t for b in ['✓ Good', '✗ Not good', '🚩 Not OK – to the admin', 'Later ›'])
    assert page.evaluate("()=>REVQ[0].opts[0].by") == 'a super-helper'                         # display only


def test_another_time_stamp_is_not_her_own(page):
    own(page, at=-5)                                                                           # an older clip of the same entry
    t = page.inner_text('#app')
    assert 'a super-helper · ' in t and 'Your recording' not in t and 'Is this recording right and clear?' in t
    assert page.locator('text=↻ Record again').count() == 0


def test_record_again_answers_the_old_one_when_a_new_one_is_kept(page):
    own(page)
    page.click('text=↻ Record again'); page.wait_for_timeout(200)
    assert page.locator('#modal #recbox').count() == 1 and page.evaluate("()=>curEditId") == 'syl_ma'
    page.click('#modal >> text=Cancel'); page.wait_for_timeout(100)                           # closed without recording: nothing answered
    assert page.evaluate("()=>[REDO, S.rev.ans.eeeeeeeeeee1, openItems().length]") == [None, None, 1]
    page.click('text=↻ Record again'); page.wait_for_timeout(200)
    page.evaluate("async ()=>{rec={id:'syl_ma',lang:'luo',blob:new Blob(['y'],{type:'audio/webm'}),fromQueue:false};await keepRec()}")
    page.wait_for_timeout(200)
    assert page.evaluate("()=>[S.rev.ans.eeeeeeeeeee1.a, openItems().length, recsUnsent()]") == ['no', 0, 1]
    assert page.evaluate("()=>RECS.get('syl_ma|luo') > S.lastSend") is True                  # the new one goes with the next send
    assert 'All checked' in page.inner_text('#app')


def test_not_good_on_her_own_clip_removes_it_and_the_plan_finds_it(page):
    own(page)
    page.evaluate("()=>KIND.syl.forEach(i=>haveLocal.add(i.id+'|luo'))")                     # every other sound is recorded
    page.click('text=✗ Not good'); page.wait_for_timeout(300)
    assert page.evaluate("()=>S.rev.ans.eeeeeeeeeee1.a") == 'no'
    assert page.evaluate(STORED) is None
    assert page.evaluate("()=>[haveLocal.has('syl_ma|luo'), RECS.has('syl_ma|luo')]") == [False, False]
    assert page.evaluate("()=>planDone(planBlocks())[0]") == page.evaluate("()=>KIND.syl.length") - 1
    page.click('text=↶ undo'); page.wait_for_timeout(100)                                      # the item comes back, the device copy stays removed
    assert page.evaluate("()=>[openItems().length, S.rev.ans.eeeeeeeeeee1]") == [1, None] and page.evaluate(STORED) is None
    assert 'a super-helper · ' in page.inner_text('#app')
    page.evaluate("()=>go('recorder',{lang:'luo'})"); page.wait_for_timeout(200)
    assert '114 / 115' in page.inner_text('.prow >> nth=0')
    page.click('.pgo'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[ctx.blk, ctx.list[ctx.i].id]") == [0, 'syl_ma']


def test_a_newer_take_on_the_device_stays(page):
    own(page, dev=5)                                                                           # recorded again after the flagged one was sent
    assert 'Your recording' not in page.inner_text('#app') and page.locator('text=↻ Record again').count() == 0
    page.click('text=✗ Not good'); page.wait_for_timeout(300)
    assert page.evaluate("()=>S.rev.ans.eeeeeeeeeee1.a") == 'no'
    assert page.evaluate(STORED) is not None and page.evaluate("()=>haveLocal.has('syl_ma|luo')") is True


def test_her_own_row_is_readable_on_small_screens(page):
    """Two buttons beside the text left it 29 px at 360 px and nothing at 320 px (the date and the hint were cut off):
    on her own row the text stands beside ▶ and the two buttons below it."""
    for w, h in ((360, 740), (320, 568)):
        page.set_viewport_size({'width': w, 'height': h}); own(page)
        r = page.evaluate("""()=>{const R=e=>e.getBoundingClientRect(), row=document.querySelector('#app .ropt'), t=R(row.querySelector('.rby')),
          bs=[...row.querySelectorAll('.rown .btn')].map(R), hit=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
          return {w:Math.round(t.width), cut:row.querySelector('.rby').scrollWidth>row.querySelector('.rby').clientWidth+1,
            over:bs.some(b=>hit(t,b)), n:bs.length, low:Math.min(...bs.map(b=>b.height)), fits:document.documentElement.scrollWidth<=innerWidth,
            inside:bs.every(b=>b.left>=R(row).left&&b.right<=R(row).right+1)}}""")
        assert r['n'] == 2 and r['w'] >= 150 and not r['cut'] and not r['over'] and r['inside'] and r['fits'], (w, r)
        assert r['low'] >= 40, (w, r)
