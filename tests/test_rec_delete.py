"""#268: 🗑 on a kept recording asks first. The 🗑 of the recorder's entry view (“‹ Last one”, #177; “Recorded (N)”, #193)
   and of the word sheet's record rows ask the same question as the 🗑 of “Review and send”; no keeps the recording and the
   screen as they were, yes removes the device's copy and says so in a toast. “Review and send” still asks once, and
   “✗ Not good” on a super-helper's own flagged recording (#176) still removes it without a question."""
from test_note_answers import served          # noqa: F401  (fixture: the app over http)
from test_recording_week import CLIP, PENDING
from test_recorder_main import opened, main, toasts, fits
from test_file_backup import start, keep
from test_recorded_list import rec_view
from test_review_own import own, STORED

ASK = 'Delete this recording from this device?'
GONE = 'Recording removed from this device'

def answer(pg, yes):
    """Answer the next question with yes or no; returns the list the questions asked are written into."""
    asked = []
    def h(d): asked.append(d.message); d.accept() if yes else d.dismiss()
    pg.once('dialog', h)
    return asked

def on_device(pg, k): return pg.evaluate("async k=>[haveLocal.has(k), !!(await DB.get(k)), RECS?RECS.has(k):null]", k)

def tap_bin(pg, where, k):
    """No first: the recording and the screen stay as they were. Then yes: it is gone and the toast says so."""
    html = pg.inner_html(where)
    asked = answer(pg, False); pg.locator(where + ' button', has_text='🗑').click(); pg.wait_for_timeout(300)
    assert asked == [ASK] and on_device(pg, k) == [True, True, True]
    assert pg.inner_html(where) == html and toasts(pg) != GONE
    asked = answer(pg, True); pg.locator(where + ' button', has_text='🗑').click(); pg.wait_for_timeout(300)
    assert asked == [ASK] and on_device(pg, k) == [False, False, False]
    assert toasts(pg) == GONE

def test_last_one_asks_first(browser, app_url):
    c, pg = opened(browser, app_url, 320, 568)
    try:
        pg.evaluate(CLIP, 'normal'); pg.evaluate(PENDING, 'syl_a'); pg.wait_for_timeout(100)
        pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)   # ✓ Keep
        pg.click('.lastone'); pg.wait_for_timeout(100)
        assert main(pg)[0] == '● Record again'
        tap_bin(pg, '#app', 'syl_a|luo')
        assert main(pg)[0] == '● Record' and pg.locator('#app button', has_text='🗑').count() == 0
        assert pg.evaluate("()=>[ctx.back, ctx.last]") == [True, 'syl_a']    # still on the same entry
        fits(pg, 320)
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_recorded_list_asks_first(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma'); rec_view(pg, 'syl')
        pg.locator('#app .recd .chip').click(); pg.wait_for_timeout(200)
        pg.locator('#app .rdl .chip').click(); pg.wait_for_timeout(200)
        assert main(pg)[0] == '● Record again'
        tap_bin(pg, '#app', 'syl_ma|luo')
        assert main(pg)[0] == '● Record'
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_word_sheet_asks_first(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'ani_dog')
        pg.evaluate("()=>{go('helper');openEdit('ani_dog')}"); pg.wait_for_timeout(200)
        row = '#modal #recbox .recline:has(b:text-is("Dholuo"))'                  # the English row has its own recording
        assert pg.locator(row + ' button', has_text='● Record again').count() == 1
        tap_bin(pg, row, 'ani_dog|luo')
        assert pg.locator(row + ' button').first.inner_text() == '● Record' and pg.locator(row + ' button', has_text='🗑').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_review_and_send_asks_once(browser, served):
    c, pg, sent, fail = start(browser, served)
    try:
        keep(pg, 'syl_ma'); pg.evaluate("()=>{ctx.ob=null;go('outbox')}"); pg.wait_for_timeout(300)
        asked = []
        pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
        pg.locator('#app button[aria-label="Take out"]').click(); pg.wait_for_timeout(400)
        assert asked == [ASK] and on_device(pg, 'syl_ma|luo') == [False, False, False]
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_not_good_on_her_own_clip_asks_nothing(page):
    asked = []
    page.on('dialog', lambda d: (asked.append(d.message), d.accept()))
    own(page)
    page.click('text=✗ Not good'); page.wait_for_timeout(300)
    assert asked == [] and page.evaluate(STORED) is None and page.evaluate("()=>S.rev.ans.eeeeeeeeeee1.a") == 'no'
