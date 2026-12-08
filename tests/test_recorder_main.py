"""#177: the recorder's entry view. One big main button in one place under the card ("● Record" → "■ Stop" → "✓ Keep";
   after a hint of the quick check "↻ Again"), the smaller buttons in a row below, "Skip ›" only while nothing is recorded
   and no clip waits, a toast when a waiting clip is dropped by leaving, "‹ Last one" back to the entry kept last, and the
   end of a block counting everything not sent yet (the same sum as the Helpers page). Chrome's fake microphone records;
   the quick check is stubbed where its result does not matter (the fake microphone's beep is not a voice)."""
from conftest import open_page
from test_note_answers import served          # noqa: F401  (fixture: the app over http)
from test_recording_week import CLIP, PENDING
from test_file_backup import start, keep, send, note, block_end
from test_mic_refused import opened as mic_opened
from test_keep_recordings import fake_recs

HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('recorder',{lang:'luo',sc:'plan',blk:0})}"
NOCHECK = "()=>{clipMeasure=async()=>null}"     # the quick check finds nothing to say

def helper(pg):
    """Open the recorder's first block and wait until it is drawn for good: the first time, the view draws itself once
    more when the recordings on the device have been counted (sendNowPill(): recScan().then(render)), after 50 ms or
    after 400. A test that reads the screen before that holds buttons that are gone a moment later."""
    pg.evaluate(HELPER); pg.wait_for_function("()=>!!RECS"); pg.wait_for_timeout(100)

def opened(browser, url, w=360, h=740):
    c, pg = open_page(browser, url, viewport={'width': w, 'height': h})
    helper(pg)
    return c, pg

def main(pg):                                    # the main button: [text, box], read in one step (the view may be drawn again between two)
    n, t, b = pg.evaluate("""()=>{const a=[...document.querySelectorAll('#app .recmain button')], e=a[0], r=e&&e.getBoundingClientRect();
      return [a.length, e&&e.innerText, e&&{x:r.left+scrollX,y:r.top+scrollY,width:r.width,height:r.height}]}""")     # the box in page coordinates (a click may scroll)
    assert n == 1
    return t, b

def has(pg, text): return pg.locator('#app button', has_text=text).count()
def toasts(pg): return pg.evaluate("()=>{const t=$('toast');return t.style.display==='block'?t.textContent:''}")

def fits(pg, w):                                 # nothing in the view is cut off at the right edge
    over = pg.evaluate("w=>[...document.querySelectorAll('#app *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>w+0.5}).map(e=>e.className||e.tagName)", w)
    assert over == [] and pg.evaluate("()=>document.documentElement.scrollWidth") <= w, over

def test_one_main_button_in_one_place(browser, app_url):
    for w, h in [(360, 740), (800, 1280), (320, 568)]:
        c, pg = opened(browser, app_url, w, h)
        try:
            pg.evaluate(NOCHECK)
            t, b0 = main(pg); assert t == '● Record' and has(pg, 'Skip ›') == 1
            assert pg.locator('.lastone').count() == 0                   # nothing kept yet in this visit
            fits(pg, w)
            pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='recording'")
            t, b1 = main(pg); assert t == '■ Stop' and has(pg, 'Skip') == 0 and pg.locator('.lastone').count() == 0
            fits(pg, w)
            pg.wait_for_timeout(700); pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='pending'")
            t, b2 = main(pg); assert t == '✓ Keep' and has(pg, 'Skip') == 0
            assert pg.locator('#app .recsub button', has_text='▶ Listen').count() == 1 and pg.locator('#app .recsub button', has_text='↻ Again').count() == 1
            fits(pg, w)
            for b in (b0, b1, b2):
                assert b['height'] >= 56 and b['width'] >= 160, b
                assert abs(b['x'] - b0['x']) <= 2 and abs(b['y'] - b0['y']) <= 2, (b0, b)
            pg.wait_for_timeout(500); pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)   # ✓ Keep: the next entry
            assert pg.evaluate("()=>[haveLocal.has('syl_a|luo'), rec, ctx.list[ctx.i].id]") == [True, None, 'syl_e']
            t, b3 = main(pg); assert t == '● Record' and has(pg, 'Skip ›') == 1 and pg.locator('.lastone').count() == 1
            assert abs(b3['x'] - b0['x']) <= 2 and abs(b3['y'] - b0['y']) <= 2
            fits(pg, w)
            assert pg.errors == [], pg.errors
        finally: c.close()

def test_a_second_tap_on_stop_does_not_keep(browser, app_url):
    c, pg = opened(browser, app_url)
    try:
        pg.evaluate(NOCHECK)
        pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='recording'")
        pg.wait_for_timeout(500); pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='pending'")
        pg.locator('#app .recmain button').click(); pg.wait_for_timeout(200)   # right after Stop: a late second tap
        assert pg.evaluate("()=>[rec&&rec.state, haveLocal.has('syl_a|luo')]") == ['pending', False]
        pg.evaluate("()=>cancelRec()")
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_quiet_clip_puts_again_in_the_main_place(page):
    page.set_viewport_size({'width': 320, 'height': 568})
    helper(page)
    _, b0 = main(page)
    page.evaluate(CLIP, 'silent'); page.evaluate(PENDING, 'syl_a'); page.wait_for_timeout(100)
    t, b = main(page); assert t == '↻ Again' and abs(b['x'] - b0['x']) <= 2 and abs(b['y'] - b0['y']) <= 2
    assert page.inner_text('#app .recsub .recwarn') == '⚠ Very quiet – record again?'
    assert page.locator('#app .recsub button', has_text='▶ Listen').count() == 1 and page.locator('#app .recsub .keepany').count() == 1
    assert has(page, '✓ Keep') == 0 and has(page, 'Skip') == 0
    fits(page, 320)
    page.click('.keepany'); page.wait_for_timeout(300)
    assert page.evaluate("()=>[haveLocal.has('syl_a|luo'), ctx.list[ctx.i].id]") == [True, 'syl_e']

def test_a_second_tap_on_stop_does_not_start_again(page):
    # the quick check has put "↻ Again" where "■ Stop" was: a late second tap on Stop must not throw the clip away
    helper(page)
    page.evaluate(CLIP, 'silent'); page.evaluate(PENDING, 'syl_a'); page.evaluate("()=>{rec.at=Date.now();render()}")
    assert main(page)[0] == '↻ Again'
    page.locator('#app .recmain button').click(); page.wait_for_timeout(100)
    assert page.evaluate("()=>[rec&&rec.state, !!(rec&&rec.blob)]") == ['pending', True] and main(page)[0] == '↻ Again'
    page.wait_for_timeout(500); page.locator('#app .recmain button').click()
    page.wait_for_function("()=>rec&&rec.state==='recording'")              # after half a second it records again, as asked
    page.evaluate("()=>cancelRec()")

def test_no_send_pill_while_a_clip_waits(page):
    # "📤 Send now (N)" opens the send sheet, which drops a waiting clip without a word: like "Skip ›", not while a clip waits
    helper(page)
    fake_recs(page, 30); page.evaluate("()=>{RECS=null;render()}"); page.wait_for_function("()=>!!RECS"); page.wait_for_timeout(100)
    assert page.locator('#app button.sendnow').count() == 1 and page.inner_text('#app button.sendnow') == '📤 Send now (30)'
    page.evaluate(CLIP, 'normal'); page.evaluate(PENDING, 'syl_a'); page.wait_for_timeout(100)
    assert main(page)[0] == '✓ Keep' and page.locator('#app button.sendnow').count() == 0
    page.evaluate("()=>{cancelRec();render()}"); page.wait_for_timeout(100)
    assert page.locator('#app button.sendnow').count() == 1

def test_leaving_with_a_waiting_clip_says_so(page):
    page.evaluate(CLIP, 'normal')
    for leave in ["()=>$('app').querySelector('.revtop .small-link').click()",                       # ‹ Plan
                  "()=>backTarget()()",                                                               # the back key
                  "()=>[...document.querySelectorAll('#app .chip')].find(b=>b.textContent==='Sounds').click()",   # a chip
                  "()=>openEdit('syl_a')"]:                                                           # ✎ on the card
        page.evaluate("()=>closeModal()"); helper(page)
        assert toasts(page) in ('', 'Recording not kept')
        page.evaluate("()=>{const t=$('toast');t.style.display='none'}")
        page.evaluate(PENDING, 'syl_a'); page.wait_for_timeout(100)
        assert has(page, 'Skip') == 0
        page.evaluate(leave); page.wait_for_timeout(200)
        assert toasts(page) == 'Recording not kept', leave
        assert page.evaluate("async()=>[rec, haveLocal.size, (await DB.keys()).length]") == [None, 0, 0]
    # leaving without a clip: no toast
    page.evaluate("()=>{closeModal();const t=$('toast');t.style.display='none'}"); helper(page)
    page.evaluate("()=>backTarget()()"); page.wait_for_timeout(100)
    assert toasts(page) == ''

def test_microphone_refused_card_stands_in_the_main_place(browser, app_url):   # #175: the card in the main place, Skip stays
    c, pg = mic_opened(browser, app_url, {'err': 'NotAllowedError', 'perm': 'denied'})
    try:
        helper(pg)
        assert pg.locator('#app .recmain .miccard').count() == 1 and has(pg, '● Record') == 0 and has(pg, 'Skip ›') == 1
        fits(pg, 412)
        assert pg.errors == [], pg.errors
    finally: c.close()

def ts(pg, id): return pg.evaluate("async id=>{const r=await DB.get(id+'|luo');return r?r.ts:null}", id)

def test_last_one(browser, app_url):
    c, pg = opened(browser, app_url, 320, 568)
    try:
        pg.evaluate(CLIP, 'normal')
        assert pg.locator('.lastone').count() == 0
        pg.evaluate(PENDING, 'syl_a'); pg.wait_for_timeout(100)
        assert pg.locator('.lastone').count() == 0                        # a clip waits: no way past it
        pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)   # ✓ Keep
        assert pg.evaluate("()=>ctx.list[ctx.i].id") == 'syl_e'
        t1 = ts(pg, 'syl_a'); assert t1
        top = pg.inner_text('#app .ptop')
        # “‹ Last one”: the entry kept last, with ▶ Listen, Record again in the main place and 🗑
        pg.click('.lastone'); pg.wait_for_timeout(100)
        assert pg.inner_text('#app .card .tt') == 'a' and main(pg)[0] == '● Record again'
        assert pg.locator('#app .recsub button', has_text='▶ Listen').count() == 1 and pg.locator('#app .recsub button', has_text='🗑').count() == 1
        assert has(pg, 'Skip') == 0 and has(pg, 'Next ›') == 1 and pg.locator('.lastone').count() == 0
        fits(pg, 320)
        # “Next ›”: back to where she was
        pg.click('#app button:has-text("Next ›")'); pg.wait_for_timeout(100)
        assert pg.evaluate("()=>[ctx.back, ctx.list[ctx.i].id]") == [False, 'syl_e'] and pg.inner_text('#app .card .tt') == 'e'
        # record it again (sent in between): one recording, newer, not sent yet; then back to where she was
        pg.evaluate("t=>{S.lastSend=t;save()}", t1)
        assert pg.evaluate("async()=>{await recScan();return recsUnsent()}") == 0
        pg.click('.lastone'); pg.wait_for_timeout(100)
        pg.evaluate(PENDING, 'syl_a'); pg.wait_for_timeout(100)
        assert has(pg, 'Next') == 0 and main(pg)[0] == '✓ Keep'          # while a clip waits: no “Next ›”
        pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)
        assert pg.evaluate("()=>[ctx.back, ctx.list[ctx.i].id, ctx.last]") == [False, 'syl_e', 'syl_a']
        assert ts(pg, 'syl_a') > t1 and pg.evaluate("async()=>(await DB.keys()).filter(k=>k.startsWith('syl_a|')).length") == 1
        assert pg.evaluate("async()=>{await recScan();return recsUnsent()}") == 1
        assert pg.inner_text('#app .ptop') == top                         # the block's count does not change
        # while recording: no “‹ Last one”
        pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='recording'")
        assert pg.locator('.lastone').count() == 0
        pg.evaluate("()=>cancelRec()")
        # a new visit starts without it
        pg.evaluate(HELPER); pg.wait_for_timeout(100)
        assert pg.locator('.lastone').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_last_one_from_the_end_of_a_block(page):
    # the entry kept last was the block's last one: "‹ Last one" is on "Block done" too, and "Next ›" leads back there
    helper(page)
    page.evaluate("()=>{const last=ctx.list[ctx.list.length-1].id; KIND.syl.forEach(i=>{if(i.id!==last)haveLocal.add(i.id+'|luo')}); go('recorder',{lang:'luo',sc:'plan',blk:0})}")
    page.wait_for_timeout(200)
    last = page.evaluate("()=>ctx.list.length===1&&ctx.list[0].id"); assert last
    assert page.locator('.lastone').count() == 0
    page.evaluate(CLIP, 'normal'); page.evaluate(PENDING, last); page.wait_for_timeout(100)
    page.locator('#app .recmain button').click(); page.wait_for_timeout(300)      # ✓ Keep: the block is done
    assert 'Block done' in page.inner_text('#app') and page.locator('#app .recmain').count() == 0
    assert page.locator('.lastone').count() == 1
    fits(page, 412)
    page.click('.lastone'); page.wait_for_timeout(100)
    word = page.evaluate("id=>luoOf(I(id))", last)
    assert page.inner_text('#app .card .tt') == word and main(page)[0] == '● Record again' and has(page, 'Next ›') == 1
    assert 'Kept already' in page.inner_text('#app') and ' / ' not in page.inner_text('#app p.note:not(.ptop)')
    page.click('#app button:has-text("Next ›")'); page.wait_for_timeout(100)
    assert 'Block done' in page.inner_text('#app')
    # a new take kept there leads back to "Block done" too, and it is still one recording
    page.click('.lastone'); page.wait_for_timeout(100)
    page.evaluate(PENDING, last); page.wait_for_timeout(100)
    page.locator('#app .recmain button').click(); page.wait_for_timeout(300)
    assert 'Block done' in page.inner_text('#app')
    assert page.evaluate("async id=>(await DB.keys()).filter(k=>k.startsWith(id+'|')).length", last) == 1
    # without anything kept in this visit the end of a block has no such link
    page.evaluate("()=>go('recorder',{lang:'luo',sc:'plan',blk:0})"); page.wait_for_timeout(200)
    assert 'Block done' in page.inner_text('#app') and page.locator('.lastone').count() == 0

def test_last_one_for_an_instruction_shows_the_written_line(page):
    page.evaluate("()=>{S.edits.ins_animal={luo:'Test Dholuo',status:'corrected',note:'',at:stamp(),by:'Mary'};save();planMemo=null}")
    page.evaluate("()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('recorder',{lang:'luo',sc:'plan',blk:1})}"); page.wait_for_timeout(200)
    assert page.evaluate("()=>ctx.list[ctx.i].id") == 'ins_animal'
    page.evaluate(CLIP, 'normal'); page.evaluate(PENDING, 'ins_animal'); page.wait_for_timeout(100)
    page.locator('#app .recmain button').click(); page.wait_for_timeout(300)
    page.click('.lastone'); page.wait_for_timeout(100)
    assert page.inner_text('#app .card .tt') == 'Test Dholuo' and page.locator('#app .card .pen').count() == 1

def test_block_end_counts_everything_not_sent(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma'); send(pg)
        assert '✓ Sent' in block_end(pg)
        # a text corrected after the send, nothing recorded
        pg.evaluate("()=>openEdit('ani_dog')"); pg.fill('#eluo', 'gwok mar test'); pg.click('#modal >> text=Save'); pg.wait_for_timeout(100)
        t = block_end(pg)
        assert '📤 1 not sent yet' in t and '✓ Sent' not in t and pg.locator('.pdone button', has_text='📤 Send now').count() == 1
        pg.locator('.pdone button', has_text='📤 Send now').click()
        pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
        pg.locator('#modal .sendb button').click(); pg.wait_for_timeout(300)
        assert '✓ Sent' in pg.inner_text('#app') and 'ani_dog' in sent[-1]['edits']
        # a note alone
        note(pg, 'a note'); t = block_end(pg); assert '📤 1 not sent yet' in t and '✓ Sent' not in t
        send(pg); assert '✓ Sent' in block_end(pg)
        # a review answer alone
        pg.evaluate("()=>{S.rev.ans.abc123abc123={a:'ok',at:stamp()};save()}")
        t = block_end(pg); assert '📤 1 not sent yet' in t and '✓ Sent' not in t
        send(pg); assert '✓ Sent' in block_end(pg)
        # recordings only: as before
        keep(pg, 'syl_mo', 'syl_mi'); t = block_end(pg); assert '📤 2 not sent yet' in t
        assert pg.errors == [], pg.errors
    finally: c.close()
