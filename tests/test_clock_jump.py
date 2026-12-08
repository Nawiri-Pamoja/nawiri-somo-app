"""Issue #152: a device clock that jumps (empty battery: 2010; or a year ahead) must not lock the PIN for years
   nor stop the review 🔁 for a year. The clock is faked with an offset (window.CLOCK) in an init script."""
from conftest import open_page

CLOCK = "(()=>{const real=Date.now.bind(Date);window.CLOCK=0;Date.now=()=>real()+window.CLOCK})()"
SUP = "()=>{S.sup={key:'x',name:'Achieng',langs:['luo'],pin:pinHash('2580')};S.helper={name:'Achieng',ok:true};delete S.pinLock;S.pinTries=0;save();helper=false;go('who')}"
YEAR = 365 * 864e5


def clock_page(browser, app_url):
    c, pg = open_page(browser, app_url); c.add_init_script(CLOCK); pg.reload(); pg.wait_for_timeout(500)
    return c, pg


def five_wrong(pg):
    pg.evaluate("()=>{helperGate();}"); pg.wait_for_timeout(200)
    assert pg.evaluate("()=>view") == 'pin'
    for _ in range(5):
        pg.fill('#pin', '1111'); pg.wait_for_timeout(100)
    assert pg.evaluate("()=>[S.pinTries, S.pinLock > Date.now()]") == [0, True]


def test_pin_lock_after_the_clock_went_back(browser, app_url):
    c, pg = clock_page(browser, app_url)
    pg.evaluate(SUP); five_wrong(pg)
    assert pg.locator('#pin').is_disabled() and 'Too many tries' in pg.inner_text('#app')
    pg.evaluate("()=>{CLOCK=-10*%d;go('pin')}" % YEAR); pg.wait_for_timeout(200)       # battery empty: 10 years back
    assert not pg.locator('#pin').is_disabled() and 'Too many tries' not in pg.inner_text('#app')
    pg.fill('#pin', '2580'); pg.wait_for_timeout(300)
    assert pg.evaluate("()=>[view, helper]") == ['helper', True]
    # "Send" and ✎ Jokony ask for the PIN without a lock too
    pg.evaluate("()=>{helper=false;S.pinLock=Date.now()+10*%d;save();sendPin()}" % YEAR); pg.wait_for_timeout(100)
    assert not pg.locator('#sendpin').is_disabled() and 'Too many tries' not in pg.inner_text('#modal')
    assert pg.evaluate("()=>pinOk('2580')") is True
    # the counter starts again: 5 new wrong tries lock for one minute
    pg.evaluate("()=>{closeModal();S.pinLock=Date.now()+10*%d;S.pinTries=0;for(let i=0;i<4;i++)pinOk('1111')}" % YEAR)
    assert pg.evaluate("()=>[S.pinTries, pinLocked()]") == [4, False]
    pg.evaluate("()=>pinOk('1111')")
    assert pg.evaluate("()=>[S.pinTries, pinLocked(), S.pinLock - Date.now() <= 60000, pinOk('2580')]") == [0, True, True, False]
    assert pg.errors == [], pg.errors; c.close()


def test_pin_lock_still_lasts_a_minute(browser, app_url):
    c, pg = clock_page(browser, app_url)
    pg.evaluate(SUP); five_wrong(pg)
    pg.evaluate("()=>{CLOCK=30000;go('pin')}"); pg.wait_for_timeout(200)              # half a minute later: still locked
    assert pg.locator('#pin').is_disabled() and 'Too many tries' in pg.inner_text('#app')
    assert pg.evaluate("()=>pinOk('2580')") is False
    pg.evaluate("()=>sendPin()"); pg.wait_for_timeout(100)
    assert pg.locator('#sendpin').is_disabled() and 'Too many tries' in pg.inner_text('#modal')
    pg.evaluate("()=>{closeModal();CLOCK=61000;go('pin')}"); pg.wait_for_timeout(200)  # a minute later: open again
    assert not pg.locator('#pin').is_disabled()
    pg.fill('#pin', '2580'); pg.wait_for_timeout(300)
    assert pg.evaluate("()=>[view, helper]") == ['helper', True]
    assert pg.errors == [], pg.errors; c.close()


# A profile in stage C with words that can be reviewed; offs[i] = due date of word i in days from today, boxes all 2.
REV = """([n, offs, runs]) => {ctx={av:'🦁',name:'Ann'};mkP('en','C');const p=P(),t=dayN(),can=canDo(p);
  const ws=KIND.w.filter(it=>reviewModes(p,it,can).length).slice(0,n); p.prog={};
  ws.forEach((it,i)=>p.prog[it.id]={b:2,d:t+offs[i]}); save();
  const r=[]; for(let k=0;k<runs;k++) r.push(reviewSession(p).map(e=>e.it&&e.it.id));
  return {ids:ws.map(it=>it.id), due:reviewDue(p).map(it=>it.id), runs:r}}"""


def test_far_dates_count_as_due_today(page):
    r = page.evaluate(REV, [6, [365] * 6, 1])
    assert sorted(r['due']) == sorted(r['ids'])                       # a year ahead (clock was ahead): due today
    page.evaluate("()=>go('home')"); page.wait_for_timeout(200)
    assert '🔁 6' in page.inner_text('.sthead')                         # 🔁 on the path shows them
    assert sorted(r['runs'][0]) == sorted(r['ids'])
    d = page.evaluate("()=>{const p=P(),id=Object.keys(p.prog)[0];return p.prog[id].d}")
    assert d > page.evaluate("()=>dayN()") + 32                        # the stored date is not changed by looking
    # the next answer sets a normal date again
    page.evaluate("()=>{const p=P(),id=Object.keys(p.prog)[0];grade(I(id),true)}")
    assert page.evaluate("()=>{const p=P(),id=Object.keys(p.prog)[0];return p.prog[id].d-dayN()}") == 4
    # normal dates are unchanged: 32 days ahead (the largest interval) and 1 day ahead are not due
    r = page.evaluate(REV, [4, [32, 1, 0, -3], 1])
    assert sorted(r['due']) == sorted(r['ids'][2:])


def test_far_dates_tie_with_today_in_the_review_order(page):
    # 12 words due today and 6 with a date a year ahead, same box: over several reviews the far ones come too
    r = page.evaluate(REV, [18, [0] * 12 + [365] * 6, 30])
    far = set(r['ids'][12:])
    assert len(r['due']) == 18
    for run in r['runs']: assert len(run) == 12
    assert sum(len(far & set(run)) for run in r['runs']) > 0
    assert far <= set().union(*[set(run) for run in r['runs']])
    # 12 overdue by 1–12 days and 6 far: the overdue ones first (#159)
    r = page.evaluate(REV, [18, [-(i + 1) for i in range(12)] + [365] * 6, 5])
    for run in r['runs']: assert set(run) == set(r['ids'][:12])
