"""#314: the guest door. A helper in the helper area opens “🎙️ Let a guest record”, types the guest's name (or not) and hands
the device over: a picture, its Dholuo word, one big button, icons only. On a device without a super-helper key for Dholuo
a guest's recording goes into np_audio like the owner's own (with the guest's name as `by`); on a device whose key covers
Dholuo it waits in a database of its own (np_guest) until the super-helper has listened and kept it. Chrome's fake
microphone records; the quick check is stubbed where its result does not matter; the Worker is a route, no network.
The letters in brackets are the tests the issue asks for."""
import json, re
import pytest
from conftest import open_page
from test_note_answers import served          # noqa: F401  (fixture: the app over http)
from test_file_backup import start, FILES
from test_mic_refused import STUB

HELPER = "()=>{S.helper={name:'Mary',ok:true};delete S.sup;save();helper=true;go('helper')}"
LUO = "()=>{S.sup={key:'k-luo',name:'Akoth',langs:['luo'],pin:pinHash('2580')};save()}"
EN = "()=>{S.sup={key:'k-en',name:'Phil',langs:['en','admin'],pin:pinHash('2580')};save()}"
NOCHECK = "()=>{clipMeasure=async()=>null}"     # the quick check finds nothing to say
DBS = "async()=>(await indexedDB.databases()).map(d=>d.name).sort()"

def helper(pg, sup=None):
    pg.evaluate(HELPER)
    if sup: pg.evaluate(sup); pg.evaluate("()=>{helper=true;go('helper')}")
    pg.evaluate(NOCHECK); pg.wait_for_timeout(150)

def door(pg, name=''):
    """the owner's way in: the button under the five work buttons, the sheet, ▶ Open the door"""
    pg.click('#app .gdoor'); pg.wait_for_selector('#gname')
    assert pg.inner_text('#modal .tt') == 'Who is recording?'
    if name: pg.fill('#gname', name)
    pg.locator('#modal button', has_text='▶ Open the door').click()
    pg.wait_for_function("()=>view==='guest'"); pg.wait_for_timeout(100)

def cur(pg): return pg.evaluate("()=>ctx.list[ctx.i]")

def record(pg):
    pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='recording'")
    pg.wait_for_timeout(800); pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='pending'")

def keep(pg):                                    # next with a recording: keep it, the thank-you, then the next card
    pg.wait_for_timeout(550); pg.click('#app .grow .gbig.gnext')
    pg.wait_for_function("()=>!rec&&ctx.thx===1"); pg.wait_for_function("()=>view!=='guest'||!ctx.thx", timeout=3000)

def rec_keep(pg):
    i = cur(pg); record(pg); keep(pg); return i

def stored(pg, db, k): return pg.evaluate("async([d,k])=>{const r=await (d==='g'?GDB:DB).get(k);return r?{by:r.by,ts:r.ts,warn:r.warn||null}:null}", [db, k])

def send(pg):                                    # “Send” (on a super-helper's device after the PIN)
    pg.evaluate("()=>{helper=true;sendAll(true)}")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')||toasts.includes('Nothing new to send ✓')", timeout=10000)
    pg.evaluate("()=>{closeModal();go('helper')}"); pg.wait_for_timeout(300)

def text(pg): return pg.inner_text('#app')

def no_english(pg, name=''):
    """what the guest sees: only the name, the Dholuo word and “Erokamano!” have letters"""
    t = text(pg)
    for w in [name, pg.evaluate("()=>{const it=I(ctx.list[ctx.i]||'');return it?luoOf(it):''}"), 'Erokamano!']:
        if w: t = t.replace(w, '')
    assert not re.search(r'[A-Za-z]', t), (pg.evaluate("()=>[ctx.i, ctx.thx, ctx.end, rec&&rec.state]"), t)
    assert pg.locator('#app [aria-label]').evaluate_all("es=>es.map(e=>e.getAttribute('aria-label')).filter(a=>/[A-Za-z]/.test(a))") == []


def test_without_a_dholuo_key_a_guest_recording_is_stored_and_sent_with_the_guest_name(browser, served):   # (d)
    for sup in [None, EN]:
        c, pg, sent, fail = start(browser, served)
        try:
            helper(pg, sup)
            assert pg.locator('#app .gdoor').inner_text() == '🎙️ Let a guest record'
            assert 'Hand the device over. Your guest sees a picture, its word and one big button.' in text(pg)
            assert 'You listen to every recording' not in text(pg)
            door(pg, '  Atieno Odhiambo  ')
            assert pg.evaluate("()=>ctx.name") == 'Atieno Odhiambo'
            i = rec_keep(pg); k = i + '|luo'
            assert stored(pg, 'a', k)['by'] == 'Atieno Odhiambo' and pg.evaluate("k=>haveLocal.has(k)", k)
            assert 'np_guest' not in pg.evaluate(DBS)
            pg.evaluate("()=>{helper=true;go('helper')}"); pg.wait_for_timeout(300)
            assert 'from guests' not in text(pg) and pg.locator('#app .gboxb').count() == 0
            send(pg)
            assert k in sent[-1]['audio'] and sent[-1]['audio'][k]['by'] == 'Atieno Odhiambo'
            assert 'np_guest' not in pg.evaluate(DBS)
            assert pg.errors == [], pg.errors
        finally: c.close()


def test_with_a_dholuo_key_the_box_is_in_no_lesson_list_count_send_or_file(browser, served):     # (a)
    c, pg, sent, fail = start(browser, served)
    try:
        helper(pg, LUO)
        assert 'You listen to every recording before it counts.' in text(pg)
        door(pg, 'Baraka')
        i = rec_keep(pg); k = i + '|luo'
        g = stored(pg, 'g', k)
        assert g['by'] == 'Baraka' and g['warn'] == [] and stored(pg, 'a', k) is None
        assert pg.evaluate("k=>[haveLocal.has(k), hasAudio(k.split('|')[0],'luo')]", k) == [False, False]   # not heard in a lesson
        pg.evaluate("()=>{RECS=null;helper=true;go('recorder',{lang:'luo',sc:'w'})}"); pg.wait_for_function("()=>!!RECS")
        assert k not in pg.evaluate("()=>[...RECS.keys()]") and i in pg.evaluate("()=>ctx.list.map(x=>x.id)")   # still to record
        pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(500)
        assert pg.inner_text('#sendn') == '– all sent ✓'
        assert pg.locator('#app .gboxb').inner_text() == '1 from guests: listen'
        pg.evaluate("()=>go('outbox')"); pg.wait_for_timeout(400)
        assert '1 guest recording waits for you to listen. It is not sent.' in text(pg) and 'Nothing new' in text(pg)
        send(pg); assert sent == [] and 'Nothing new to send ✓' in pg.evaluate("()=>toasts")
        pg.evaluate("()=>exportAll(false)"); pg.wait_for_timeout(400)
        assert pg.evaluate("()=>files.length") == 0 and pg.evaluate("()=>toasts[toasts.length-1]") == 'Nothing new since the last file'
        pg.evaluate("()=>exportAll(true)"); pg.wait_for_timeout(400)                       # 📦 everything again: not in it either
        assert pg.evaluate("()=>files.length") == 0
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_keep_sends_it_once_with_the_guest_name_also_when_recorded_before_the_last_send(browser, served):   # (b)
    c, pg, sent, fail = start(browser, served)
    try:
        helper(pg, LUO)
        door(pg, 'Baraka'); i = rec_keep(pg); k = i + '|luo'
        pg.evaluate("()=>{helper=true;go('helper')}"); pg.wait_for_timeout(300)
        pg.evaluate("t=>{kmOther('helper');$('kmt').value=t;kmOtherSave('helper')}", 'a note'); send(pg)       # a send after the recording
        assert len(sent) == 1 and k not in sent[0]['audio']
        assert stored(pg, 'g', k)['ts'] < pg.evaluate("()=>S.lastSend")
        pg.click('#app .gboxb'); pg.wait_for_selector('#app .gbrow')
        row = pg.inner_text('#app .gbrow')
        assert 'Baraka' in row and pg.evaluate("i=>I(i).en", i) in row and pg.evaluate("i=>luoOf(I(i))", i) in row
        assert 'Listen to each one. ✓ Keep: it goes out with your next Send, with the guest\'s name. 🗑 Remove: it never leaves this device.' in text(pg)
        pg.evaluate("()=>{window.PLAYED=0;const p=playBlob;playBlob=b=>{PLAYED++;return p(b)}}")
        pg.wait_for_timeout(300); assert pg.evaluate("()=>PLAYED") == 0                     # nothing plays by itself
        pg.locator('#app .gbrow button', has_text='▶ Listen').click(); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>PLAYED") == 1
        pg.locator('#app .gbrow button', has_text='✓ Keep').click(); pg.wait_for_timeout(400)
        a = stored(pg, 'a', k)
        assert a['by'] == 'Baraka' and a['ts'] > pg.evaluate("()=>S.lastSend") and stored(pg, 'g', k) is None
        assert pg.evaluate("k=>haveLocal.has(k)", k) and 'Nothing left to listen to.' in text(pg)
        send(pg); assert len(sent) == 2 and sent[1]['audio'][k]['by'] == 'Baraka'
        send(pg); assert len(sent) == 2                                                     # exactly once
        assert pg.locator('#app .gboxb').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_keep_never_overwrites_and_remove_asks_first(browser, served):        # (c)
    c, pg, sent, fail = start(browser, served)
    try:
        helper(pg, LUO)
        door(pg); i1 = rec_keep(pg); i2 = rec_keep(pg)
        pg.evaluate("async k=>{await DB.put(k,{blob:new Blob(['own'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Akoth'});haveLocal.add(k);RECS=null}", i1 + '|luo')
        pg.evaluate("()=>{helper=true;go('guestbox')}"); pg.wait_for_timeout(300)
        rows = pg.locator('#app .gbrow')
        assert rows.count() == 2
        r1 = rows.nth(0)
        assert 'There is a recording of this word already.' in r1.inner_text() and r1.locator('button', has_text='Keep').count() == 0
        assert r1.locator('button', has_text='▶ Listen').count() == 1 and r1.locator('button', has_text='🗑 Remove').count() == 1
        pg.evaluate("k=>guestBoxKeep(k)", i1 + '|luo'); pg.wait_for_timeout(300)
        assert stored(pg, 'a', i1 + '|luo')['by'] == 'Akoth' and stored(pg, 'g', i1 + '|luo') is not None
        pg.once('dialog', lambda d: d.dismiss())
        r1.locator('button', has_text='🗑 Remove').click(); pg.wait_for_timeout(200)
        assert stored(pg, 'g', i1 + '|luo') is not None
        pg.once('dialog', lambda d: (d.message == 'Delete this recording from this device?') and d.accept())
        pg.locator('#app .gbrow').nth(0).locator('button', has_text='🗑 Remove').click(); pg.wait_for_timeout(300)
        assert stored(pg, 'g', i1 + '|luo') is None and stored(pg, 'a', i1 + '|luo')['by'] == 'Akoth' and pg.locator('#app .gbrow').count() == 1
        assert pg.evaluate("i=>luoOf(I(i))", i2) in pg.inner_text('#app .gbrow')
        assert pg.errors == [], pg.errors
    finally: c.close()


@pytest.mark.parametrize('sup', [None, LUO])
def test_an_empty_name_is_guests_never_the_owner(page, sup):                   # (e)
    helper(page, sup)
    assert page.evaluate("()=>S.helper.name") == 'Mary'
    door(page, '   ')
    i = rec_keep(page)
    assert stored(page, 'g' if sup else 'a', i + '|luo')['by'] == 'Guests'


def test_a_second_name_counts_from_then_on_and_leaving_forgets_it(page):        # (f)
    helper(page)
    door(page, 'Akinyi')
    assert page.inner_text('#app .gname') == 'Akinyi'
    i1 = rec_keep(page)
    page.click('#app .gname'); page.wait_for_selector('#gname')
    assert page.input_value('#gname') == 'Akinyi' and page.evaluate("()=>view") == 'guest'
    page.fill('#gname', 'Otieno'); page.locator('#modal button', has_text='OK').click(); page.wait_for_timeout(100)
    assert page.inner_text('#app .gname') == 'Otieno' and page.evaluate("()=>view") == 'guest'
    i2 = rec_keep(page)
    page.click('#app .gname'); page.locator('#modal button', has_text='Cancel').click(); page.wait_for_timeout(100)
    assert page.evaluate("()=>ctx.name") == 'Otieno'
    assert stored(page, 'a', i1 + '|luo')['by'] == 'Akinyi' and stored(page, 'a', i2 + '|luo')['by'] == 'Otieno'
    page.click('#app .gtop .x'); page.wait_for_timeout(100)
    page.evaluate("()=>{helper=true;go('helper')}"); door(page)
    assert page.evaluate("()=>ctx.name") == '' and page.inner_text('#app .gname') == ''
    i3 = rec_keep(page)
    assert stored(page, 'a', i3 + '|luo')['by'] == 'Guests'


def test_a_key_for_dholuo_later_the_old_one_stays_the_next_goes_into_the_box(page):   # (g)
    helper(page)
    door(page, 'Akinyi'); i1 = rec_keep(page)
    page.evaluate(LUO)
    i2 = rec_keep(page)
    assert stored(page, 'a', i1 + '|luo')['by'] == 'Akinyi' and stored(page, 'g', i1 + '|luo') is None
    assert stored(page, 'g', i2 + '|luo')['by'] == 'Akinyi' and stored(page, 'a', i2 + '|luo') is None


def test_a_device_without_the_guest_database_starts_as_before(browser, app_url):     # (h)
    c, pg = open_page(browser, app_url)
    try:
        pg.evaluate("""async()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur='p1';
          S.sup={key:'k-luo',name:'Akoth',langs:['luo'],pin:pinHash('2580')};save();
          await DB.put('ani_dog|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:1764900000000,by:'Mary'})}""")
        pg.reload(); pg.wait_for_timeout(1200)
        assert pg.evaluate("()=>[view, haveLocal.has('ani_dog|luo')]") == ['home', True]
        assert pg.evaluate(DBS) == ['np_audio']                                          # starting makes no np_guest
        pg.evaluate("()=>{helper=true;go('helper')}"); pg.wait_for_timeout(400)          # the Helpers page reads the (empty) box
        assert pg.locator('#app .gboxb').count() == 0 and pg.locator('#app .gdoor').count() == 1
        assert pg.errors == [], pg.errors
    finally: c.close()


@pytest.mark.parametrize('sup', [None, LUO])
def test_the_door_ends_helper_mode_and_leaves_to_where_the_gear_was_tapped(page, sup):   # (i)
    page.evaluate("()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur='p1';save();go('home')}")
    if sup: page.evaluate(sup)
    for leave in ["()=>document.querySelector('#app .gtop .x').click()", "()=>backTarget()()"]:
        for start in ['home', 'who']:
            page.evaluate("s=>go(s)", start); page.wait_for_timeout(100)
            page.click('.hgear'); page.evaluate("()=>{helper=true;S.helper={name:'Mary',ok:true};save();adultClose();go('helper')}")
            page.evaluate(NOCHECK); door(page)
            assert page.evaluate("()=>[helper, QUICK, learnOK, AREA[view]||'']") == [False, False, False, '']
            assert page.evaluate("()=>document.body.className") == 'full'
            page.evaluate(leave); page.wait_for_timeout(150)
            assert page.evaluate("()=>[view, helper]") == [start, False], (leave, start)
            page.evaluate("()=>helperGate()"); page.wait_for_timeout(100)
            assert page.evaluate("()=>view") == ('pin' if sup else 'gate')


def test_the_door_shows_only_open_words_with_a_picture_once_each(page):      # (j)
    helper(page, LUO)
    page.evaluate("""async()=>{const a=stageAWords().filter(it=>guestOk(it)).map(it=>it.id); window.OWNREC=a[0]; window.BOXED=a[1];
      await DB.put(OWNREC+'|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Mary'}); haveLocal.add(OWNREC+'|luo');
      await GDB.put(BOXED+'|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Guests',warn:[]})}""")
    page.evaluate("()=>{helper=true;go('helper')}"); page.wait_for_timeout(300)
    door(page)
    seen = page.evaluate("""()=>{const out=[]; while(view==='guest'&&ctx.i<ctx.list.length){out.push(ctx.list[ctx.i]); guestSkip();} return out}""")
    assert len(seen) == len(set(seen)) and len(seen) > 100
    bad = page.evaluate("""s=>s.filter(id=>{const it=I(id); return it.kind!=='w'||!it.picOk||!luoOf(it)||statusOf(it)==='unsure'||hasAudio(id,'luo')||['cvc','tr'].includes(it.topic)})""", seen)
    assert bad == []
    assert page.evaluate("()=>[OWNREC, BOXED]") not in seen and not set(page.evaluate("()=>[OWNREC, BOXED]")) & set(seen)
    stage_a = page.evaluate("()=>stageAWords().filter(guestOk).map(it=>it.id)")
    assert seen[:len(stage_a)] == stage_a and len(stage_a) > 40                  # stage A first, in course order
    assert page.evaluate("()=>KIND.w.filter(it=>statusOf(it)==='unsure').length") > 0   # there are “not sure” words to leave out
    no_english(page)                                                             # the end of the list: a thank-you, ✕
    assert page.locator('#app .gthx').count() == 1 and page.locator('#app .grow .gx').count() == 1
    page.click('#app .grow .gx'); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") in ('who', 'home')


def test_no_english_on_the_guest_screen_in_any_state(page):                    # (k)
    helper(page)
    door(page, 'Akinyi')
    no_english(page, 'Akinyi')
    page.click('#app .grow .gbig'); page.wait_for_function("()=>rec&&rec.state==='recording'"); no_english(page, 'Akinyi')
    page.wait_for_timeout(800); page.click('#app .grow .gbig'); page.wait_for_function("()=>rec&&rec.state==='pending'"); no_english(page, 'Akinyi')
    page.evaluate("()=>{rec.warn=['quiet'];render()}"); no_english(page, 'Akinyi')     # a flag of the quick check: no text
    page.evaluate("()=>{rec.warn=['short'];render()}"); no_english(page, 'Akinyi')     # quiet has no next (#319): keep a short one
    assert page.locator('#app .grow .gbig.gagain').count() == 1 and page.locator('#app .grow .gsm.gnext').count() == 1
    page.wait_for_timeout(500); page.click('#app .grow .gsm.gnext'); page.wait_for_function("()=>ctx.thx===1")
    no_english(page, 'Akinyi')
    page.wait_for_function("()=>!ctx.thx")
    assert page.evaluate("async()=>{const k=(await DB.keys())[0];return (await DB.get(k)).by}") == 'Akinyi'
    page.click('#app .gname'); assert page.locator('#modal').count() == 1                   # the only English behind the door
    page.evaluate("()=>closeModal()")
    # the device is full: a thank-you screen with ✕, and the owner finds a line on her next visit of the Helpers page
    page.evaluate("()=>{window.PUT=DB.put;DB.put=async()=>{throw new DOMException('full','QuotaExceededError')}}")
    record(page); page.wait_for_timeout(550); page.click('#app .grow .gbig.gnext'); page.wait_for_function("()=>ctx.end===1")
    no_english(page, 'Akinyi')
    assert page.locator('#app .gthx').count() == 1 and page.locator('#app .grow .gx').count() == 1
    page.evaluate("()=>{DB.put=PUT}")
    page.click('#app .grow .gx'); page.evaluate("()=>{helper=true;go('helper')}")
    assert "⚠ A guest's recording was not saved: this device is full. Make some space." in text(page)
    page.evaluate("()=>render()"); assert 'was not saved' in text(page)                    # stays during this visit
    page.evaluate("()=>go('helper')"); assert 'was not saved' not in text(page)             # found once


def test_microphone_refused_the_door_does_not_open(browser, app_url):           # (k)
    c, pg = open_page(browser, app_url); c.add_init_script(STUB % json.dumps({'err': 'NotAllowedError', 'perm': 'denied'})); pg.reload(); pg.wait_for_timeout(600)
    try:
        helper(pg)
        pg.click('#app .gdoor'); pg.fill('#gname', 'Akinyi'); pg.locator('#modal button', has_text='▶ Open the door').click(); pg.wait_for_timeout(300)
        assert pg.evaluate("()=>[view, helper]") == ['helper', True] and pg.locator('#app .miccard').count() == 1
        pg.evaluate("()=>{MIC.err='';MIC.perm='granted'}")
        pg.locator('#app .miccard button').click(); pg.wait_for_function("()=>view==='guest'")
        assert pg.evaluate("()=>[ctx.name, helper]") == ['Akinyi', False]
        assert pg.errors == [], pg.errors
    finally: c.close()


SPY = """()=>{window.LOG=[]; window.FAKE=[];
  window.Audio=function(u){this.src=u; FAKE.push(this); this.play=()=>{LOG.push('play'); return Promise.resolve()}; this.pause=()=>{this.paused=true}};
  const ab=audioBlob; window.audioBlob=async(id,l)=>{LOG.push(id+'|'+l); return ab(id,l)};
  window.tts=async(t,l)=>{LOG.push('tts:'+t); return true}}"""

@pytest.mark.parametrize('recorded', [True, False])
def test_the_spoken_line_plays_once_only_as_a_dholuo_recording(page, recorded):   # (l)
    helper(page)
    assert page.evaluate("()=>[I('ins_guest').en, I('ins_guest').luo, I('ins_guest').kind]") == ['Look at the picture. Say its word. Then listen.', '', 'ins']
    assert page.evaluate("()=>emo(I('ins_guest').pic).includes('<img')")
    if recorded:
        page.evaluate("async()=>{await DB.put('ins_guest|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Akoth'});haveLocal.add('ins_guest|luo')}")
    page.evaluate(SPY); page.evaluate("()=>{S.set.entts=true;S.set.sw=true;save()}")
    door(page); page.wait_for_timeout(300)
    log = page.evaluate("()=>LOG")
    assert log == (['ins_guest|luo', 'play'] if recorded else []), log
    assert page.locator('#app .gins').count() == (1 if recorded else 0)
    page.evaluate("()=>render()"); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG") == log                                     # once, not on a redraw
    page.evaluate("()=>guestSkip()"); page.wait_for_timeout(300)               # the next card: silent
    assert page.evaluate("()=>LOG") == log
    if recorded:
        page.click('#app .gins'); page.wait_for_timeout(200)
        assert page.evaluate("()=>LOG")[len(log):] == ['ins_guest|luo', 'play']
    page.evaluate("()=>{LOG.length=0}")
    record(page); page.wait_for_timeout(300)
    assert page.evaluate("()=>LOG") == ['play']                                # only the guest's own new recording


SIZES = [(360, 560), (360, 616), (320, 568), (800, 1280)]

def inside(pg, h, w, when):
    boxes = pg.evaluate("""()=>['.gcard .pic', '.gcard .rdw .hand', '.grow .gbig'].map(s=>{const e=document.querySelector('#app '+s), r=e&&e.getBoundingClientRect();
      return [s, r&&[r.left, r.top, r.right, r.bottom]]})""")
    for s, b in boxes:
        assert b and b[0] >= 0 and b[1] >= 0 and b[2] <= w + 0.5 and b[3] <= h + 0.5, (when, s, b, (w, h))
    assert pg.evaluate("()=>document.documentElement.scrollWidth") <= w

@pytest.mark.parametrize('size', SIZES)
def test_picture_word_and_main_button_inside_the_window_after_every_tap(browser, app_url, size):   # (m)
    w, h = size
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        pg.wait_for_timeout(500); helper(pg); door(pg, 'Akinyi Achieng Odhiambo Atieno')
        for n in range(3):
            inside(pg, h, w, 'open %d' % n)
            pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='recording'"); inside(pg, h, w, 'record')
            pg.wait_for_timeout(800); pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='pending'"); inside(pg, h, w, 'stop')
            pg.wait_for_timeout(550); pg.click('#app .grow .gagain'); pg.wait_for_function("()=>rec&&rec.state==='recording'"); inside(pg, h, w, 'again')
            pg.wait_for_timeout(800); pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='pending'"); inside(pg, h, w, 'stop 2')
            keep(pg); inside(pg, h, w, 'next')
            pg.click('#app .grow .gsm.gskip'); pg.wait_for_timeout(100); inside(pg, h, w, 'next without a recording')
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_again_and_next_take_no_tap_in_the_first_half_second(page):           # (n)
    helper(page); door(page)
    page.click('#app .grow .gbig'); page.wait_for_function("()=>rec&&rec.state==='recording'")
    page.wait_for_timeout(800); page.click('#app .grow .gbig'); page.wait_for_function("()=>rec&&rec.state==='pending'")
    page.evaluate("()=>{rec.at=Date.now()}")
    page.click('#app .grow .gbig.gnext'); page.click('#app .grow .gagain'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[rec&&rec.state, ctx.thx||0, haveLocal.size]") == ['pending', 0, 0]
    page.evaluate("()=>{rec.warn=['clipped'];rec.at=Date.now();render()}")        # with a flag: ↻ is the big one, ▶ the small one
    page.click('#app .grow .gbig.gagain'); page.click('#app .grow .gsm.gnext'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[rec&&rec.state, ctx.thx||0, haveLocal.size]") == ['pending', 0, 0]
    page.wait_for_timeout(500); page.click('#app .grow .gbig.gagain'); page.wait_for_function("()=>rec&&rec.state==='recording'")
    page.evaluate("()=>cancelRec()")


# ---- after the review (three findings, fixed by the coordination) ----

def test_microphone_refused_the_card_is_inside_the_window(browser, app_url):
    """Finding 1 of the review: after “▶ Open the door” with a refused microphone the sheet closed and the card with the
       way to switch the microphone on lay below the window at 360×560 and 320×568 (y 571–763 and 592–805): the owner saw
       nothing happen. The card is brought into view."""
    for w, h in [(360, 560), (320, 568), (360, 616)]:
        c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
        c.add_init_script(STUB % json.dumps({'err': 'NotAllowedError', 'perm': 'denied'})); pg.reload(); pg.wait_for_timeout(1200)
        try:
            helper(pg)
            pg.click('#app .gdoor'); pg.locator('#modal button', has_text='▶ Open the door').click()
            pg.wait_for_selector('#app .miccard'); pg.wait_for_timeout(300)
            b = pg.evaluate("()=>{const r=document.querySelector('#app .miccard').getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom),innerHeight]}")
            assert b[0] >= 0 and b[1] <= b[2], (w, h, b)
            assert pg.errors == [], pg.errors
        finally: c.close()


def test_the_door_shows_no_entry_whose_picture_is_text(page):
    """Finding 2 of the review: 34 of the door's 290 entries had text as their “picture” (the numbers 1–500, = and ½):
       a big “21” above its Dholuo word, for a guest who needs no reading. They are left out."""
    helper(page)
    pics = page.evaluate("()=>guestList().map(id=>[id, I(id).pic, I(id).topic])")
    assert len(pics) > 200, len(pics)
    assert [p for p in pics if re.fullmatch(r"[\w½=']+", p[1])] == [] and [p for p in pics if p[2] == 'num'] == []
    assert page.evaluate("()=>guestOk(I('ani_dog'))") is True                     # a word with a real picture stays


def test_before_a_recording_the_small_next_is_quiet(page):
    """Finding 3 of the review: before a recording the small ▶ (go on without one) was full orange beside a pale record
       button, the strongest thing on the screen. It is white now, as ↻; the orange ▶ appears only with a recording."""
    helper(page); door(page)
    WHITE, ORANGE = 'rgb(255, 255, 255)', page.evaluate("()=>{const d=document.createElement('i');d.style.color='var(--sun)';document.body.append(d);const c=getComputedStyle(d).color;d.remove();return c}")
    bg = lambda sel: page.evaluate("s=>getComputedStyle(document.querySelector(s)).backgroundColor", sel)
    assert page.locator('#app .grow .gnext').count() == 0 and bg('#app .grow .gsm.gskip') == WHITE
    i = cur(page); page.click('#app .grow .gsm.gskip'); page.wait_for_timeout(100)
    assert cur(page) != i and page.evaluate("()=>haveLocal.size") == 0                 # it still goes on without a recording
    record(page)
    assert bg('#app .grow .gbig.gnext') == ORANGE and bg('#app .grow .gsm.gagain') == WHITE


def test_a_long_name_does_not_shrink_the_icons(browser, app_url):
    """A note of the review: with a 40-character name the edit icon shrank to about 10 px and ✕ to 42 px at 320 px."""
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 568})
    try:
        helper(pg); door(pg, 'Nyar Kanyamwa Min Akinyi Kod Otieno Mos')
        m = pg.evaluate("()=>{const w=s=>Math.round(document.querySelector(s).getBoundingClientRect().width);return [w('#app .gtop .x'), w('#app .gname .ico'), document.documentElement.scrollWidth<=innerWidth]}")
        short = (pg.evaluate("()=>{ctx.name='Atieno';render()}"), pg.evaluate("()=>Math.round(document.querySelector('#app .gname .ico').getBoundingClientRect().width)"))[1]
        assert m[0] >= 44 and m[1] == short and m[2], (m, short)
    finally: c.close()


# ---- #319: a guest's double tap, and a clip without a voice ----

def touch_tap(pg, sel):
    b = pg.locator(sel).bounding_box(); pg.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)

@pytest.mark.parametrize('gap', [150, 300, 450])
def test_a_double_tap_on_record_does_not_end_the_recording(browser, app_url, gap):
    """A guest who has never used a phone often taps twice: the second tap lands on stop, in the same place. Stop takes no
       tap in the first 0.7 s after the start; a tap after 0.8 s stops as before."""
    c, pg = open_page(browser, app_url, viewport={'width': 360, 'height': 740}, has_touch=True, is_mobile=True)
    try:
        pg.wait_for_timeout(300); helper(pg); door(pg, 'Akinyi')
        touch_tap(pg, '#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='recording'")
        pg.wait_for_timeout(gap); touch_tap(pg, '#app .grow .gbig'); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>rec&&rec.state") == 'recording' and pg.locator('#app .grow .gbig.rec.on').count() == 1
        pg.wait_for_timeout(800); touch_tap(pg, '#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='pending'")
        pg.wait_for_timeout(550); touch_tap(pg, '#app .grow .gagain'); pg.wait_for_function("()=>rec&&rec.state==='recording'")
        pg.wait_for_timeout(gap); touch_tap(pg, '#app .grow .gbig'); pg.wait_for_timeout(200)           # after again too
        assert pg.evaluate("()=>rec&&rec.state") == 'recording'
        pg.evaluate("()=>cancelRec()")
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_the_recorder_still_stops_at_once(page):
    """The recorder and the word sheet are unchanged: their stop has no wait."""
    page.evaluate("()=>{S.helper={name:'Mary',ok:true};save();helper=true;clipMeasure=async()=>null}")
    page.evaluate("()=>startRec('ani_dog','luo')"); page.wait_for_function("()=>rec&&rec.state==='recording'")
    page.evaluate("()=>stopRec()"); page.wait_for_function("()=>rec&&rec.state==='pending'")
    page.evaluate("()=>cancelRec()")


def flagged(pg, flags):
    pg.evaluate("f=>{rec.warn=f;rec.at=Date.now()-1000;render()}", flags); pg.wait_for_timeout(50)

def test_a_clip_without_a_voice_cannot_be_kept_and_a_flagged_next_is_white(page):
    helper(page); door(page, 'Akinyi')
    WHITE = 'rgb(255, 255, 255)'
    bg = lambda sel: page.evaluate("s=>getComputedStyle(document.querySelector(s)).backgroundColor", sel)
    record(page)
    flagged(page, ['quiet'])
    assert page.locator('#app .gnext').count() == 0 and page.locator('#app .grow .gbig.gagain').count() == 1
    page.evaluate("()=>guestKeep()"); page.wait_for_timeout(300)                             # not even when called
    assert page.evaluate("async()=>[rec&&rec.state, ctx.thx||0, haveLocal.size, (await DB.keys()).length]") == ['pending', 0, 0, 0]
    page.click('#app .grow .gsm:last-child')                                                   # listen stays
    # the small white ▶ drops the clip and goes on: a guest who does not know the word is not stuck on it (review of PR #329)
    assert page.locator('#app .grow .gsm.gskip').count() == 1 and bg('#app .grow .gsm.gskip') == WHITE
    was = cur(page); page.evaluate("()=>{rec.at=Date.now()}"); page.click('#app .grow .gsm.gskip')
    assert page.evaluate("()=>rec&&rec.state") == 'pending' and cur(page) == was                # no tap in the first 0.5 s
    page.wait_for_timeout(600); page.click('#app .grow .gsm.gskip'); page.wait_for_timeout(300)
    assert page.evaluate("async()=>[rec, ctx.thx||0, haveLocal.size, (await DB.keys()).length]") == [None, 0, 0, 0] and cur(page) != was
    assert page.locator('#app .grow .gbig.rec').count() == 1                                    # the next card, ready to record
    for i, f in enumerate([['short'], ['long'], ['clipped'], ['short', 'clipped']]):
        record(page)
        flagged(page, f)
        assert page.locator('#app .grow .gsm.gnext').count() == 1 and bg('#app .grow .gsm.gnext') == WHITE, f
        page.click('#app .grow .gsm.gnext'); page.wait_for_function("()=>ctx.thx===1")
        page.wait_for_function("()=>!ctx.thx"); assert page.evaluate("()=>haveLocal.size") == i + 1, f
    record(page); flagged(page, [])
    assert page.locator('#app .grow .gsm.gnext').count() == 0 and bg('#app .grow .gbig.gnext') != WHITE  # without a flag: big and orange


@pytest.mark.parametrize('size', SIZES)
def test_the_row_keeps_its_place_in_every_state(browser, app_url, size):
    w, h = size
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        pg.wait_for_timeout(300); helper(pg); door(pg, 'Akinyi')
        pos = lambda: pg.evaluate("()=>[...document.querySelectorAll('#app .grow > *')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)]})")
        first = pos(); assert len(first) == 3
        pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='recording'"); assert pos() == first, 'recording'
        pg.wait_for_timeout(800); pg.click('#app .grow .gbig'); pg.wait_for_function("()=>rec&&rec.state==='pending'")
        for f in [[], ['quiet'], ['short'], ['long', 'clipped']]:
            flagged(pg, f); assert pos() == first, f
            inside(pg, h, w, str(f))
        pg.evaluate("()=>cancelRec()")
        assert pg.errors == [], pg.errors
    finally: c.close()
