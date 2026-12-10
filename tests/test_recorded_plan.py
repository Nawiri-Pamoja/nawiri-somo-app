"""#267: "Recorded (N)" of #193 also inside each block of the recording plan and in every list of the recorder. Built
   sentences (kind g) and little words (kind sw) are in no dictionary, so after "‹ Last one" there was no way back to a
   take kept earlier. The switch lists the block's (or list's) entries that have a voice (`hasAudio()`), in their order;
   a tap opens the entry view of #177 ("● Record again" in the main place, "▶ Listen", 🗑, ✎ where the card has it).
   The plan's counts, ▶ Continue and the order of the entries do not change; the main button never moves when
   recordings come. Chrome's fake microphone records; the quick check is stubbed (its beep is not a voice)."""
from test_note_answers import served          # noqa: F401  (fixture: the app over http)
from test_file_backup import start, keep, send, new_count
from test_recorder_main import main, fits
from test_recorded_list import switch, listed, reload, again

def gblock(pg):                  # the first block of the plan with built sentences: its index and its entries' ids
    return pg.evaluate("()=>{const B=planBlocks().B, i=B.findIndex(b=>b.items.filter(x=>x.kind==='g').length>=4); return [i, B[i].items.map(x=>x.id)]}")

def block(pg, blk, rd=False):
    pg.evaluate("a=>go('recorder',{lang:'luo',sc:'plan',blk:a[0],rd:a[1]?1:0})", [blk, rd]); pg.wait_for_function("()=>!!RECS"); pg.wait_for_timeout(150)

def test_built_sentences_in_a_block_after_reload_and_send(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        blk, items = gblock(pg); assert blk >= 0
        g = [i for i in items if pg.evaluate("id=>I(id).kind", i) == 'g']
        two = [g[3], g[1]]                                                   # kept out of order: the list keeps the block's
        keep(pg, *two)
        plan = pg.evaluate("()=>planDone(planBlocks())")
        for step in ('now', 'reload', 'send'):
            if step == 'reload': reload(pg)
            if step == 'send': send(pg); reload(pg); assert 'all sent' in new_count(pg)
            block(pg, blk)
            assert switch(pg) == [['Recorded (2)', False]], step
            first = pg.evaluate("()=>ctx.list[0].id")
            assert first not in two and pg.evaluate("()=>ctx.list.every(x=>!hasAudio(x.id,'luo'))")   # without the switch: as before
            pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
            assert switch(pg) == [['Recorded (2)', True]], step
            assert pg.evaluate("()=>ctx.list.map(x=>x.id)") == [g[1], g[3]], step         # in the order of the block
            assert listed(pg) == pg.evaluate("a=>a.map(id=>luoOf(I(id)))", [g[1], g[3]])
            assert pg.locator('#app .revtop .small-link', has_text='‹ Plan').count() == 1
            assert pg.evaluate("()=>planDone(planBlocks())") == plan, step              # the plan's counts do not change
        old = pg.evaluate("id=>DB.get(id+'|luo').then(r=>r.ts)", g[3])
        pg.locator('#app .rdl .chip').nth(1).click(); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>ctx.list[ctx.i].id") == g[3]
        assert pg.locator('#app .recsub button', has_text='▶ Listen').count() == 1 and pg.locator('#app .recsub button', has_text='🗑').count() == 1
        assert pg.locator('#app .recnav', has_text='‹ All recorded').count() == 1 and pg.locator('#app .recnav', has_text='Next ›').count() == 1
        again(pg)                                                             # "● Record again" in the main place
        assert pg.evaluate("()=>ctx.list[ctx.i].id") == g[3]                  # she stays on it
        assert pg.evaluate("id=>DB.keys().then(k=>k.filter(x=>x.startsWith(id+'|')))", g[3]) == [g[3] + '|luo']
        assert pg.evaluate("id=>DB.get(id+'|luo').then(r=>r.ts)", g[3]) > old > 0
        assert pg.evaluate("()=>planDone(planBlocks())") == plan
        assert '(1 new)' in new_count(pg)                                     # counted as not sent
        send(pg); assert list(sent[-1]['audio']) == [g[3] + '|luo']
        block(pg, blk)                                                        # switched off: ▶ Continue's place is as before
        assert switch(pg) == [['Recorded (2)', False]] and pg.evaluate("()=>ctx.list[0].id") == first
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_the_main_button_keeps_its_place_in_a_block(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        pg.evaluate("()=>{clipMeasure=async()=>null}")
        blk, items = gblock(pg)
        for w, h in [(360, 740), (360, 560), (320, 568), (800, 1280)]:
            pg.set_viewport_size({'width': w, 'height': h})
            pg.evaluate("async()=>{for(const k of await DB.keys()) await DB.del(k); haveLocal.clear(); RECS=null}")
            block(pg, blk); assert switch(pg) == [['Recorded (0)', False]] and pg.locator('#app .recd button').count() == 0
            assert pg.evaluate("()=>ctx.list[0].id") == items[0]; t0, b0 = main(pg); fits(pg, w)
            keep(pg, *items[1:4])                                             # not the entry on the screen: only the switch changes
            block(pg, blk); assert switch(pg) == [['Recorded (3)', False]]
            assert pg.evaluate("()=>ctx.list[0].id") == items[0]; t3, b3 = main(pg); fits(pg, w)
            assert t0 == t3 == '● Record' and b0 == b3, (w, h, b0, b3)
            pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200); fits(pg, w)
            pg.locator('#app .rdl .chip').first.click(); pg.wait_for_timeout(200); fits(pg, w)
            assert main(pg)[0] == '● Record again'
            pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='recording'"); fits(pg, w)
            pg.wait_for_timeout(600); pg.locator('#app .recmain button').click(); pg.wait_for_function("()=>rec&&rec.state==='pending'"); fits(pg, w)
            pg.evaluate("()=>cancelRec()")
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_every_entry_of_the_plan_and_of_every_list_can_be_reached(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        pg.evaluate("()=>{const P=planBlocks(); P.B.forEach(b=>b.items.forEach(x=>{hosted.luo[x.id]='x'}))}")   # everything published
        n = pg.evaluate("()=>planBlocks().B.length")
        for blk in range(n):
            block(pg, blk, True)
            want = pg.evaluate("b=>planBlocks().B[b].items.map(x=>x.id)", blk)
            assert switch(pg) == [[f'Recorded ({len(want)})', True]], blk
            assert pg.evaluate("()=>ctx.list.map(x=>x.id)") == want, blk
            assert pg.locator('#app .rdl .chip').count() == len(want), blk
        for lang, scs in (('luo', ['path', 'syl', 'w', 'p', 's', 'g', 'ins']), ('en', ['path', 'w', 'p', 's', 'g', 'abc', 'sw'])):
            for sc in scs:                                                    # every other list has the switch too
                pg.evaluate("a=>go('recorder',{lang:a[0],sc:a[1]})", [lang, sc]); pg.wait_for_timeout(100)
                s = switch(pg); assert len(s) == 1 and s[0][0].startswith('Recorded ('), (lang, sc, s)
        pg.evaluate("()=>{hosted.en=hosted.en||{};KIND.sw.slice(0,2).forEach(x=>{hosted.en[x.id]='x'})}"); pg.evaluate("()=>go('recorder',{lang:'en',sc:'sw'})"); pg.wait_for_timeout(100)
        assert switch(pg) == [['Recorded (2)', False]]
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>ctx.list.map(x=>x.id)") == pg.evaluate("()=>KIND.sw.slice(0,2).map(x=>x.id)")
        assert pg.locator('#app .revtop .small-link', has_text='‹ Helpers').count() == 1
        assert pg.errors == [], pg.errors
    finally: c.close()
