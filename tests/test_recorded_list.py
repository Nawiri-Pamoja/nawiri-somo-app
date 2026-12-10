"""#193: "Recorded (N)" in the recorder's lists "Sounds" and "Instructions" (the dictionary has neither; since #267 also
   in every other list and each block of the plan, tests/test_recorded_plan.py). A small switch
   above the entry lists the entries of the list that have a recording on this device; a tap opens the entry view of #177
   ("● Record again" in the main place, "▶ Listen", 🗑, ✎ on the card). Also after a reload and after a send; a new take
   replaces the old one (newer stamp, not sent); ✎ changes the written line (not sent). Without the switch: as before.
   Also the wording of the two send sheets: "💾 Save a backup file" (a file is not a send, #174)."""
from test_note_answers import served          # noqa: F401  (fixture: the app over http)
from test_file_backup import start, keep, send, new_count, sheet, HELPER, FILES
from test_recorder_main import main, fits

NOCHECK = "()=>{clipMeasure=async()=>null}"     # the quick check finds nothing to say (the fake microphone's beep is not a voice)

def rec_view(pg, sc, rd=False):
    pg.evaluate("a=>go('recorder',{lang:'luo',sc:a[0],rd:a[1]?1:0})", [sc, rd]); pg.wait_for_function("()=>!!RECS"); pg.wait_for_timeout(150)

def switch(pg): return pg.evaluate("()=>[...document.querySelectorAll('#app .recd .chip')].map(b=>[b.innerText,b.classList.contains('on')])")
def listed(pg): return pg.evaluate("()=>[...document.querySelectorAll('#app .rdl .chip')].map(b=>b.innerText)")

def reload(pg):
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate(HELPER); pg.wait_for_timeout(300); pg.evaluate(FILES)

def again(pg):                   # record the entry once more with the big button and keep it, as a helper does
    pg.evaluate(NOCHECK)
    t, _ = main(pg); assert t == '● Record again'
    pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='recording'")
    pg.wait_for_timeout(700); pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='pending'")
    pg.wait_for_timeout(600); pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>!rec"); pg.wait_for_timeout(200)

def test_recorded_sounds_after_reload_and_send(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_mo', 'syl_ma', 'syl_mi')
        rec_view(pg, 'syl')
        assert switch(pg) == [['Recorded (3)', False]]
        L = pg.evaluate("()=>ctx.list.map(x=>x.id)")                  # without the switch: as before, only entries without a voice
        assert not {'syl_ma', 'syl_mo', 'syl_mi'} & set(L) and len(L) == pg.evaluate("()=>KIND.syl.length") - 3
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert switch(pg) == [['Recorded (3)', True]]
        order = pg.evaluate("()=>KIND.syl.map(x=>x.id).filter(id=>['syl_ma','syl_mo','syl_mi'].includes(id))")
        assert listed(pg) == [pg.evaluate("id=>I(id).luo", i) for i in order]   # in the order of the list
        send(pg); reload(pg)
        assert 'all sent' in new_count(pg)
        rec_view(pg, 'syl')
        assert switch(pg) == [['Recorded (3)', False]]                  # after a send and a reload
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert len(listed(pg)) == 3
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)  # off again: the list as before
        assert switch(pg) == [['Recorded (3)', False]] and pg.evaluate("()=>ctx.list.length") == len(L)
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_record_again_from_the_list(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma', 'syl_mo'); send(pg)
        old = pg.evaluate("async()=>(await DB.get('syl_ma|luo')).ts")
        plan = pg.evaluate("()=>planDone(planBlocks())")
        rec_view(pg, 'syl', True)
        pg.locator('#app .rdl .chip', has_text=pg.evaluate("()=>I('syl_ma').luo")).first.click(); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>ctx.list[ctx.i].id") == 'syl_ma'
        assert pg.locator('#app .recsub button', has_text='▶ Listen').count() == 1 and pg.locator('#app .recsub button', has_text='🗑').count() == 1
        assert pg.locator('#app .recnav', has_text='Next ›').count() == 1 and pg.locator('#app .recnav', has_text='‹ All recorded').count() == 1
        again(pg)
        assert pg.evaluate("()=>ctx.list[ctx.i].id") == 'syl_ma'              # she stays on it: ▶ Listen plays the new take
        t, _ = main(pg); assert t == '● Record again'
        keys = pg.evaluate("async()=>(await DB.keys()).filter(k=>k.startsWith('syl_ma|'))")
        assert keys == ['syl_ma|luo']                                         # still one recording for the entry
        assert pg.evaluate("async()=>(await DB.get('syl_ma|luo')).ts") > old > 0
        assert pg.evaluate("()=>planDone(planBlocks())") == plan              # the plan's counts do not change
        assert switch(pg) == [['Recorded (2)', True]]
        assert '(1 new)' in new_count(pg)                                     # counted as not sent
        send(pg); assert list(sent[-1]['audio']) == ['syl_ma|luo']
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_instruction_line_corrected_from_the_list(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        ins = pg.evaluate("()=>KIND.ins[0].id")
        pg.evaluate("id=>{openEdit(id);$('eluo').value='Mbele?';saveEdit()}", ins)
        keep(pg, ins); send(pg)
        assert 'all sent' in new_count(pg)
        rec_view(pg, 'ins')
        assert switch(pg) == [['Recorded (1)', False]]
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert listed(pg) == ['Mbele?']                                       # the written sentence
        pg.locator('#app .rdl .chip').click(); pg.wait_for_timeout(200)
        assert pg.inner_text('#app .card .tt') == 'Mbele?'
        pg.locator('#app .card .pen').click(); pg.wait_for_selector('#eluo')
        pg.fill('#eluo', 'Mbele mar?'); pg.locator('#modal button', has_text='Save').click(); pg.wait_for_timeout(200)
        assert pg.evaluate("id=>S.edits[id].luo", ins) == 'Mbele mar?'
        assert pg.inner_text('#app .card .tt') == 'Mbele mar?' and pg.evaluate("()=>ctx.list[ctx.i].id") == ins
        assert '(1 new)' in new_count(pg)                                     # the change counts as not sent
        send(pg); assert sent[-1]['edits'][ins]['luo'] == 'Mbele mar?' and sent[-1]['audio'] == {}
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_no_switch_without_recordings_and_fits_320(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        pg.set_viewport_size({'width': 320, 'height': 568})
        for sc in ('syl', 'ins'):                                             # nothing recorded: pale, not a button (its line is there from the start)
            rec_view(pg, sc); assert switch(pg) == [['Recorded (0)', False]] and pg.locator('#app .recd button').count() == 0
        keep(pg, 'syl_ma', 'ani_dog')
        rec_view(pg, 'w'); assert switch(pg) == [['Recorded (1)', False]]     # since #267 in every list
        pg.evaluate("()=>go('recorder',{lang:'luo',sc:'plan',blk:0})"); pg.wait_for_timeout(200)
        assert switch(pg) == [['Recorded (1)', False]]                        # and in the plan's blocks (#267)
        rec_view(pg, 'ins'); assert switch(pg) == [['Recorded (0)', False]]   # nothing recorded among the instructions
        rec_view(pg, 'syl'); assert switch(pg) == [['Recorded (1)', False]]; fits(pg, 320)
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200); fits(pg, 320)
        pg.locator('#app .rdl .chip').click(); pg.wait_for_timeout(200); fits(pg, 320)
        pg.once('dialog', lambda d: d.accept())                               # 🗑 asks first (#268)
        pg.locator('#app .recsub button', has_text='🗑').click(); pg.wait_for_timeout(300)   # deleted: the switch stays to go back
        assert switch(pg) == [['Recorded (0)', True]] and not pg.evaluate("()=>haveLocal.has('syl_ma|luo')")
        pg.locator('#app .recnav button', has_text='Next ›').click(); pg.wait_for_timeout(200)
        assert listed(pg) == [pg.evaluate("()=>I('syl_ma').luo")]               # the list keeps what was there when it opened
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert switch(pg) == [['Recorded (0)', False]] and pg.locator('#app .recd button').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_the_main_button_keeps_its_place_when_recordings_come(browser, served):
    # one main button in one place (#177): the switch must not push it down after the first or the tenth kept sound
    c, pg, sent, fail = start(browser, served)
    try:
        for w in (360, 320):
            pg.set_viewport_size({'width': w, 'height': 740})
            pg.evaluate("async()=>{for(const k of await DB.keys()) await DB.del(k); haveLocal.clear(); RECS=null}")
            rec_view(pg, 'syl'); _, b0 = main(pg)
            ids = pg.evaluate("()=>KIND.syl.slice(0,12).map(i=>i.id)")
            keep(pg, *ids[:3]); rec_view(pg, 'syl'); assert switch(pg) == [['Recorded (3)', False]]; _, b3 = main(pg)
            keep(pg, *ids[3:]); rec_view(pg, 'syl'); assert switch(pg) == [['Recorded (12)', False]]; _, b12 = main(pg)
            assert b0['y'] == b3['y'] == b12['y'] and b0['x'] == b3['x'] == b12['x'], (w, b0, b3, b12)
            fits(pg, w)
    finally: c.close()

def test_a_published_take_that_is_not_on_this_device_is_in_the_list(browser, served):
    # 🗑 after a send, another device, cleared browser data: the voice children hear can still be reached and recorded again
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma')
        pg.evaluate("()=>{hosted.luo.syl_ma='x';hosted.luo.syl_mo='x'}")          # both published; only syl_ma is on this device
        rec_view(pg, 'syl'); assert switch(pg) == [['Recorded (2)', False]]
        assert 'Recorded here: 2 of' in pg.inner_text('#app .recd .note')         # the two numbers count the same
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert listed(pg) == pg.evaluate("()=>['syl_ma','syl_mo'].map(i=>I(i).luo)")
        pg.locator('#app .rdl .chip').first.click(); pg.wait_for_timeout(200)
        pg.once('dialog', lambda d: d.accept())                               # 🗑 asks first (#268)
        pg.locator('#app .recsub button', has_text='🗑').click(); pg.wait_for_timeout(300)   # the device copy goes, the published voice stays
        assert not pg.evaluate("()=>haveLocal.has('syl_ma|luo')") and main(pg)[0] == '● Record again'
        rec_view(pg, 'syl'); assert switch(pg) == [['Recorded (2)', False]]       # still reachable on the next visit
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        pg.locator('#app .rdl .chip').nth(1).click(); pg.wait_for_timeout(200)     # the one that never was on this device
        assert main(pg)[0] == '● Record again' and pg.locator('#app .recsub button', has_text='🗑').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_send_sheets_offer_a_backup_file(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma')
        c.set_offline(True); pg.evaluate("()=>sendAll()"); pg.wait_for_timeout(200)
        t = sheet(pg); assert 'No internet' in t and '💾 Save a backup file' in t and 'instead' not in t
        pg.evaluate("()=>closeModal()"); c.set_offline(False); pg.wait_for_timeout(200)
        fail['n'] = 1; pg.evaluate("()=>sendAll()")
        pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Not sent yet')", timeout=10000)
        t = sheet(pg); assert '💾 Save a backup file' in t and 'instead' not in t
        pg.click('#modal >> text=💾 Save a backup file'); pg.wait_for_timeout(400)   # what it does is unchanged: a file, no send
        assert pg.evaluate("()=>files.length") == 1 and sent == []
        assert pg.errors == [], pg.errors
    finally: c.close()
