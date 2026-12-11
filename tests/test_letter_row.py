"""Issue #201: stage B shows its progress without digits, as a row of the 27 letters (LIT_SEQ, handwriting font) between
the stage's heading and the path. A letter is learnt when its letter lesson is passed (coloured like a finished node),
the others are pale and do nothing. Only on stage B; it fits small screens and the next lesson is still scrolled into view.
Issue #218: the small row is a picture (no button inside); once a letter is learnt the whole row is one button that opens
the letters big in a sheet, where a tap on a learnt letter says its sound (never a lesson). When the path opens and the row
and the next lesson do not fit in the window together, the page stays at the top for 1.5 s, then scrolls to the lesson,
unless the child swiped, scrolled or tapped something that can be tapped meanwhile.
Issue #283: a tap on nothing (the heading, empty space) in the pause no longer stops it, and when the letters sheet closes
(✕, a tap outside, the back key) the next lesson comes back into view if it is not completely inside the window."""
import pytest
from conftest import open_page, SIGN

ROW = """()=>{const r=document.querySelector('.lrow'); if(!r) return null;
  return {label:r.getAttribute('aria-label'), cells:[...r.querySelectorAll('.lc')].map(c=>({t:c.textContent, ok:c.classList.contains('ok'),
    btn:c.tagName==='BUTTON', lab:c.getAttribute('aria-label'), tab:c.tabIndex, hand:!!c.querySelector('.hand')})),
  tag:r.tagName, inner:r.querySelectorAll('button,[tabindex],[onclick],[aria-label]').length, edge:getComputedStyle(r).boxShadow}}"""
BIG = """()=>{const r=document.querySelector('#modal .lbig'); if(!r) return null;
  return [...r.querySelectorAll('.lc')].map(c=>({t:c.textContent, ok:c.classList.contains('ok'), btn:c.tagName==='BUTTON', tab:c.tabIndex,
    hand:!!c.querySelector('.hand'), edge:getComputedStyle(c).boxShadow}))}"""
SPY = """()=>{window.LOG=[]; window.Audio=function(u){this.src=u; this.play=()=>{LOG.push('play'); return Promise.resolve()}; this.pause=()=>{}};
  const ab=audioBlob; window.audioBlob=async(id,l)=>{LOG.push(id+'|'+l); return ab(id,l)}; window.tts=async(t,l)=>{LOG.push('tts:'+t); return true}}"""
REC = """async(k)=>{await DB.put(k,{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:Date.now(),by:'Test'}); haveLocal.add(k)}"""


def make(page, d='en', start='A'):
    page.evaluate("([d,s])=>{S.set.openAll=false;S.set.sw=false;ctx={av:'🦁',name:'Ann'};mkP(d,s)}", [d, start])


def lesson(page, l):
    return page.evaluate("l=>PATH.find(u=>u.kind==='LT'&&u.l===l).id", l)


def test_new_child_sees_27_pale_letters_in_order(page):
    make(page)
    assert page.evaluate(ROW) is None                       # stage A is shown first: no row
    page.evaluate("go('home',{stage:'B'})")
    r = page.evaluate(ROW)
    assert r['label'] == 'Letters learnt'
    assert [c['t'] for c in r['cells']] == page.evaluate("LIT_SEQ")
    assert len(r['cells']) == 27 and all(c['hand'] for c in r['cells'])
    assert not any(c['ok'] or c['btn'] or c['tab'] >= 0 for c in r['cells'])     # pale: not a button, not focusable
    assert r['tag'] == 'DIV' and r['inner'] == 0 and r['edge'] == 'none'          # #218: a picture without an edge
    page.click('.lrow'); page.wait_for_timeout(200)                                  # does nothing
    assert page.locator('#modal').count() == 0 and page.evaluate("view") == 'home'
    # between the heading and the path, no digits
    assert page.evaluate("()=>{const r=document.querySelector('.lrow');return r.previousElementSibling.classList.contains('sthead')&&r.nextElementSibling.classList.contains('path')}")
    assert not any(ch.isdigit() for ch in page.inner_text('.lrow'))


def test_learnt_means_the_letter_lesson_is_passed(page):
    make(page)
    page.evaluate("([a,m,o])=>{const p=P();p.stars[a]=3;p.stars[m]=2;p.stars[o]=1;save()}", [lesson(page, x) for x in 'amo'])
    page.evaluate("go('home',{stage:'B'})")
    r = page.evaluate(ROW)
    assert [c['t'] for c in r['cells'] if c['ok']] == ['a', 'm']            # 1 star: not passed yet
    assert not any(c['btn'] or c['lab'] for c in r['cells'])                        # #218: the cells say nothing
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, "ng'"))
    page.evaluate("go('home',{stage:'B'})")
    assert [c['t'] for c in page.evaluate(ROW)['cells'] if c['ok']] == ['a', 'm', "ng'"]


def test_no_row_on_other_stages_or_without_stage_b(page):
    make(page)
    page.evaluate("()=>{S.set.openAll=true}")
    for s in ['A', 'B2', 'C', 'D', 'H']:
        page.evaluate("s=>go('home',{stage:s})", s)
        assert page.evaluate("document.querySelector('.stages .on').dataset.st") == s
        assert page.locator('.lrow').count() == 0, s
    for d, start in [('en', 'C'), ('luo', 'C')]:            # Anyalo somo and learners of Dholuo have no stage B
        make(page, d, start)
        for s in page.evaluate("stagesFor(P()).map(s=>s.id)"):
            page.evaluate("s=>go('home',{stage:s})", s)
            assert page.locator('.lrow').count() == 0, (d, s)


def test_one_learnt_letter_makes_the_row_one_button_that_opens_the_sheet(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'm'))
    page.evaluate("go('home',{stage:'B'})")
    r = page.evaluate(ROW)
    assert r['tag'] == 'BUTTON' and r['label'] == 'Letters learnt' and r['inner'] == 0
    assert r['edge'] != 'none' and '4px' in r['edge']                                # press-line
    assert [c['t'] for c in r['cells'] if c['ok']] == ['m']
    page.click('.lrow'); page.wait_for_timeout(200)
    big = page.evaluate(BIG)
    assert [c['t'] for c in big] == page.evaluate("LIT_SEQ") and all(c['hand'] for c in big)
    assert [c['t'] for c in big if c['ok']] == ['m'] and all(c['btn'] and c['edge'] != 'none' for c in big if c['ok'])
    assert not any(c['btn'] or c['tab'] >= 0 for c in big if not c['ok'])           # pale: not a button, not focusable
    assert not any(ch.isdigit() for ch in page.inner_text('#modal'))
    assert page.evaluate("()=>[view, ctx.stage, !!ses]") == ['home', 'B', False]


def test_sheet_closes_with_its_button_a_tap_outside_and_the_back_key_first(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'a'))
    page.evaluate("go('home',{stage:'B'})")
    page.click('.lrow'); page.wait_for_timeout(200)
    page.click('#modal .sendb button'); page.wait_for_timeout(100)
    assert page.locator('#modal').count() == 0
    page.click('.lrow'); page.wait_for_timeout(200)
    page.mouse.click(10, 10); page.wait_for_timeout(100)                             # the dimmed page above the sheet
    assert page.locator('#modal').count() == 0 and page.evaluate("view") == 'home'
    page.click('.lrow'); page.wait_for_timeout(300)
    page.go_back(); page.wait_for_timeout(300)
    assert page.locator('#modal').count() == 0 and page.evaluate("view") == 'home'
    page.go_back(); page.wait_for_timeout(300)
    assert page.evaluate("view") == 'who'


def test_tap_on_a_learnt_letter_says_its_sound_pale_does_nothing(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'm'))
    page.evaluate(SPY)
    page.evaluate(REC, 'syl_ma|luo'); page.evaluate(REC, 'syl_ta|luo')
    page.evaluate("go('home',{stage:'B'})")
    page.click('.lrow'); page.wait_for_timeout(200)
    assert page.evaluate("()=>LOG") == []                                            # opening the sheet says nothing
    page.click('#modal .lc.ok'); page.wait_for_timeout(300)
    assert page.evaluate("()=>LOG") == ['syl_ma|luo', 'play']
    assert page.evaluate("()=>[view, ctx.stage, !!ses]") == ['home', 'B', False]
    page.evaluate("()=>{LOG.length=0}")
    page.locator('#modal .lc', has_text='t').first.click(); page.wait_for_timeout(300)   # t is pale: nothing
    assert page.evaluate("()=>LOG") == [] and page.evaluate("view") == 'home'
    assert page.locator('#modal').count() == 1 and page.locator('#modal .lbig button').count() == 1


def test_no_recording_no_sound(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'a'))
    page.evaluate(SPY)
    page.evaluate("go('home',{stage:'B'})")
    page.click('.lrow'); page.wait_for_timeout(200)
    page.click('#modal .lc.ok'); page.wait_for_timeout(300)
    assert not any(x == 'play' or x.startswith('tts:') for x in page.evaluate("()=>LOG"))
    assert page.evaluate("view") == 'home'


@pytest.mark.parametrize('w,h', [(320, 568), (360, 560)])
def test_sheet_cells_are_big_and_fit(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        page.evaluate("()=>{const p=P();PATH.filter(u=>u.kind==='LT').slice(0,9).forEach(u=>p.stars[u.id]=3);save()}")
        page.evaluate("go('home',{stage:'B'})")
        page.click('.lrow'); page.wait_for_timeout(300)
        m = page.evaluate("""()=>{const cs=[...document.querySelectorAll('#modal .lc')].map(c=>c.getBoundingClientRect()), sh=document.querySelector('#modal .sheet');
          const gaps=[], rows=[...new Set(cs.map(r=>Math.round(r.top)))].sort((a,b)=>a-b);
          cs.forEach((r,i)=>{const n=cs[i+1]; if(n&&Math.round(n.top)===Math.round(r.top)) gaps.push(n.left-r.right)});
          for(let i=1;i<rows.length;i++){const a=cs.filter(r=>Math.round(r.top)===rows[i-1]), b=cs.filter(r=>Math.round(r.top)===rows[i]); gaps.push(Math.min(...b.map(r=>r.top))-Math.max(...a.map(r=>r.bottom)))}
          const all=[...document.querySelectorAll('#modal, #modal *')].map(e=>e.getBoundingClientRect()).filter(r=>r.width);
          return {n:cs.length, w:Math.min(...cs.map(r=>r.width)), h:Math.min(...cs.map(r=>r.height)), gap:Math.min(...gaps), left:Math.min(...all.map(r=>r.left)),
            right:Math.max(...all.map(r=>r.right)), sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight, sb:sh.getBoundingClientRect().bottom,
            st:sh.getBoundingClientRect().top, scroll:sh.scrollHeight>sh.clientHeight, ov:getComputedStyle(sh).overflowY}}""")
        assert m['n'] == 27 and m['w'] >= 56 and m['h'] >= 56 and m['gap'] >= 8, m
        assert m['left'] >= 0 and m['right'] <= m['iw'] and m['sw'] <= m['iw'], m
        assert m['st'] >= 0 and m['sb'] <= m['ih'] + 1, m                                 # higher than the window: it scrolls inside
        assert not m['scroll'] or m['ov'] in ('auto', 'scroll'), m
        page.locator('#modal .lc.ok').last.scroll_into_view_if_needed(); page.locator('#modal .lc.ok').last.click()
        assert page.locator('#modal .sendb button').count() == 1
        assert page.errors == []
    finally:
        c.close()


@pytest.mark.parametrize('w,h', [(320, 568), (360, 560), (412, 860)])
def test_row_fits_and_next_lesson_stays_in_view(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        # stage A done, some letters learnt: the frontier is in B, the home screen opens there
        page.evaluate("()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);PATH.filter(u=>u.stage==='B').slice(0,12).forEach(u=>p.stars[u.id]=3);save()}")
        page.evaluate("go('home')"); page.wait_for_timeout(2500)                     # #218: after the pause with the row
        assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'B'
        m = page.evaluate("""()=>{const r=document.querySelector('.lrow').getBoundingClientRect(), cs=[...document.querySelectorAll('.lrow .lc')].map(c=>c.getBoundingClientRect());
          const n=document.getElementById('nownode').getBoundingClientRect();
          return {h:r.height, lines:new Set(cs.map(c=>Math.round(c.top))).size, minH:Math.min(...cs.map(c=>c.height)), right:Math.max(r.right,...cs.map(c=>c.right)),
            left:Math.min(r.left,...cs.map(c=>c.left)), sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight, nt:n.top, nb:n.bottom,
            fs:Math.min(...[...document.querySelectorAll('.lrow .hand')].map(e=>parseFloat(getComputedStyle(e).fontSize)))}}""")
        assert m['lines'] <= 3 and m['h'] <= 120, m
        assert m['minH'] >= 32 and m['fs'] >= 20, m
        assert m['left'] >= 0 and m['right'] <= m['iw'] and m['sw'] <= m['iw'], m
        assert m['nt'] >= 0 and m['nb'] <= m['ih'], m
        assert page.errors == []
    finally:
        c.close()


INVIEW = """s=>{const e=document.querySelector(s).getBoundingClientRect(), h=Math.max(0, document.querySelector('header').getBoundingClientRect().bottom),
  nav=document.getElementById('nav').getBoundingClientRect().top; return e.top>=h-1&&e.bottom<=nav+1}"""     # inside the window, above the bottom bar
TWELVE = "()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);PATH.filter(u=>u.stage==='B').slice(0,12).forEach(u=>p.stars[u.id]=3);save()}"


@pytest.mark.parametrize('w,h,motion', [(360, 560, 'no-preference'), (320, 568, 'no-preference'), (360, 560, 'reduce'), (320, 568, 'reduce')])
def test_path_opens_on_the_row_then_goes_to_the_next_lesson(browser, app_url, w, h, motion):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, reduced_motion=motion)
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(200)
        assert page.evaluate(INVIEW, '.lrow') and not page.evaluate(INVIEW, '#nownode')
        assert page.evaluate("scrollY") == 0
        page.wait_for_timeout(2300)                                                     # 2.5 s after the path opened
        assert page.evaluate(INVIEW, '#nownode') and not page.evaluate(INVIEW, '.lrow')
        assert page.evaluate("homeWait") is None and page.errors == []
    finally:
        c.close()


def swipe(page, sel, dy):
    """a real touch swipe (the browser scrolls the page and cancels the pointer), starting on the middle of sel"""
    x, y = page.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2]}", sel)
    cdp = page.context.new_cdp_session(page)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    for i in range(1, 16):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y - dy * i / 15}]}); page.wait_for_timeout(16)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    cdp.detach()


def settle(page):
    """wait for the end of the scrolling: scrollY the same for 12 frames in a row"""
    page.evaluate("""()=>new Promise(r=>{let y=scrollY, n=0; const f=()=>{if(scrollY===y){if(++n>=12) return r(true)} else {y=scrollY; n=0} requestAnimationFrame(f)}; requestAnimationFrame(f)})""")


def tap(page, sel):
    x, y = page.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2]}", sel)
    page.touchscreen.tap(x, y)


@pytest.mark.parametrize('how', ['wheel', 'swipe'])
def test_a_swipe_or_scroll_in_the_pause_stops_the_automatic_scroll(browser, app_url, how):
    # #283: was [touch] with a tap on the heading; such a tap no longer stops the pause (see the test below), a swipe does
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True)
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        if how == 'wheel':
            page.mouse.move(180, 300); page.mouse.wheel(0, 150); page.wait_for_timeout(300)
        else:
            swipe(page, '.sthead h2', 150); settle(page)                              # starts on the heading: nothing to tap there
            assert page.evaluate("homeWait") is None                                    # the swipe stopped the pause
        y = page.evaluate("scrollY")
        assert y > 0
        page.wait_for_timeout(2500)
        assert page.evaluate("scrollY") == y and page.evaluate("view") == 'home'
        assert not page.evaluate(INVIEW, '#nownode')
        assert page.errors == []
    finally:
        c.close()


FOUR = "()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);PATH.filter(u=>u.stage==='B').slice(0,4).forEach(u=>p.stars[u.id]=3);save()}"   # 2 letters learnt (a, m)


@pytest.mark.parametrize('n', ['four', 'twelve'])
@pytest.mark.parametrize('w,h', [(360, 560), (320, 568)])
def test_a_tap_on_nothing_in_the_pause_does_not_stop_it(browser, app_url, w, h, n):
    # #283: a tap on the heading is not yet the child doing something; 2.5 s after the path opened the next lesson is in view
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True)
    try:
        make(page); page.evaluate(FOUR if n == 'four' else TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        assert page.evaluate("homeWait!==null") and page.evaluate(INVIEW, '.lrow') and not page.evaluate(INVIEW, '#nownode')
        tap(page, '.sthead h2'); page.wait_for_timeout(100)
        assert page.evaluate("homeWait!==null")                                   # the pause goes on
        page.wait_for_function("homeWait===null", timeout=3000); settle(page)
        assert page.evaluate(INVIEW, '#nownode') and page.evaluate("view") == 'home' and page.locator('#modal').count() == 0
        assert page.errors == []
    finally:
        c.close()


def test_a_tap_on_the_gear_in_the_pause_stops_it(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True)
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        tap(page, '.hgear'); page.wait_for_timeout(100)
        assert page.evaluate("homeWait") is None and page.locator('#amenu').count() == 1
        page.wait_for_timeout(2000)
        assert page.evaluate("scrollY") == 0 and not page.evaluate(INVIEW, '#nownode')
        assert page.errors == []
    finally:
        c.close()


OUTSIDE = """()=>{const m=document.getElementById('modal'); for(const [x,y] of [[innerWidth/2,4],[4,4],[innerWidth-4,4],[4,innerHeight/2],[innerWidth-4,innerHeight/2],[innerWidth/2,innerHeight-4]])
  if(document.elementFromPoint(x,y)===m) return [x,y]; return null}"""


@pytest.mark.parametrize('how', ['close', 'outside', 'back'])
@pytest.mark.parametrize('n', ['four', 'twelve'])
@pytest.mark.parametrize('w,h', [(360, 560), (320, 568)])
def test_after_the_letters_sheet_the_next_lesson_comes_back(browser, app_url, w, h, n, how):
    # #283: a tap on the row in the pause stopped the automatic scroll for good; after the sheet the page stayed at the top
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True)
    try:
        make(page); page.evaluate(FOUR if n == 'four' else TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        assert page.evaluate("homeWait!==null")
        tap(page, '.lrow'); page.wait_for_timeout(300)
        assert page.locator('#modal .lbig').count() == 1 and page.evaluate("homeWait") is None
        page.wait_for_timeout(1500)                                                    # past the end of the pause: nothing moved
        assert page.evaluate("scrollY") == 0
        if how == 'close':
            tap(page, '#modal .sendb button')
        elif how == 'outside':
            xy = page.evaluate(OUTSIDE); assert xy, 'no dimmed page outside the sheet'
            page.touchscreen.tap(*xy)
        else:
            page.go_back()
        page.wait_for_function("!document.getElementById('modal')", timeout=3000); settle(page)
        assert page.evaluate("view") == 'home' and page.evaluate(INVIEW, '#nownode')
        assert page.errors == []
    finally:
        c.close()


def test_after_the_letters_sheet_on_a_tablet_held_upright(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 800, 'height': 1280}, has_touch=True)
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        tap(page, '.lrow'); page.wait_for_timeout(300)
        tap(page, '#modal .sendb button')
        page.wait_for_function("!document.getElementById('modal')", timeout=3000); settle(page)
        assert page.evaluate(INVIEW, '#nownode') and page.errors == []
    finally:
        c.close()


def test_after_the_letters_sheet_opened_from_the_pencil_tile_nothing_scrolls(browser, app_url):
    # a tap on a stage tile: nothing scrolls by itself (#218), also not when the sheet closes
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True)
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home',{stage:'B'})"); page.wait_for_timeout(300)
        tap(page, '.lrow'); page.wait_for_timeout(300)
        tap(page, '#modal .sendb button'); page.wait_for_timeout(100); settle(page)
        assert page.locator('#modal').count() == 0 and page.evaluate("scrollY") == 0
        assert page.errors == []
    finally:
        c.close()


@pytest.mark.parametrize('w,h', [(320, 568), (320, 520), (360, 520)])
def test_the_sheets_close_button_is_in_the_window_when_it_opens(browser, app_url, w, h):
    # 27 big letters are higher than a small window: the sheet scrolls inside, and ✕ stays at its lower edge
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page); page.evaluate(TWELVE); page.evaluate("go('home',{stage:'B'})")
        page.click('.lrow'); page.wait_for_timeout(300)
        r = page.evaluate("()=>{const b=document.querySelector('#modal .sendb button').getBoundingClientRect(); return [b.top, b.bottom, b.height, innerHeight]}")
        assert r[0] >= 0 and r[1] <= r[3] + 0.5 and r[2] >= 48, r
        # since #285 the ✕ is a drawn icon: what lies at the button's middle is the button or its icon, and the button shows ✕ (SIGN)
        assert page.evaluate("()=>{const B=document.querySelector('#modal .sendb button'), b=B.getBoundingClientRect(), e=document.elementFromPoint(b.left+b.width/2, b.top+b.height/2); return !!e && B.contains(e) && (" + SIGN + ")(B)}") == '✕'
        # the last letter can be scrolled free above ✕
        page.evaluate("()=>{const s=document.querySelector('#modal .sheet'); s.scrollTop=s.scrollHeight}"); page.wait_for_timeout(100)
        assert page.evaluate("()=>{const l=[...document.querySelectorAll('#modal .lc')].pop().getBoundingClientRect(), b=document.querySelector('#modal .sendb').getBoundingClientRect(); return l.bottom<=b.top+0.5&&l.top>=0}")
        page.click('#modal .sendb button'); page.wait_for_timeout(100)
        assert page.locator('#modal').count() == 0 and page.errors == []
    finally:
        c.close()


@pytest.mark.parametrize('touch', [False, True])
def test_app_start_with_one_profile_one_pause_a_tap_on_nothing_keeps_it(browser, app_url, touch):
    # the app opens the path of the only profile by itself and draws it again after 0.8 s: still one pause of 1.5 s.
    # #283: a tap on the heading in the first moments no longer stops the automatic scroll (was: it did)
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True)
    try:
        make(page); page.evaluate(TWELVE)
        page.reload(); page.wait_for_timeout(300)
        assert page.evaluate("view") == 'home' and page.evaluate("scrollY") == 0 and page.evaluate(INVIEW, '.lrow')
        if touch: tap(page, '.sthead h2')                                              # on the heading: nothing to tap there
        page.wait_for_timeout(1000)                                                    # 1.3 s: the screen has been drawn again
        assert page.evaluate("scrollY") == 0
        page.wait_for_function("homeWait===null", timeout=3000); settle(page)          # the end of the pause and of the scrolling
        assert page.evaluate(INVIEW, '#nownode')
        assert page.evaluate("homeWait") is None and page.errors == []
    finally:
        c.close()


def test_the_pencil_tile_shows_stage_b_from_the_top_without_scrolling(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560})
    try:
        make(page); page.evaluate(TWELVE)
        page.evaluate("go('home',{stage:'B'})"); page.wait_for_timeout(2500)
        assert page.evaluate("scrollY") == 0 and page.evaluate(INVIEW, '.lrow')
    finally:
        c.close()


def test_row_and_node_fit_together_no_pause(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 412, 'height': 860})
    try:
        make(page)                                     # a new profile, stage A passed: the first lesson of stage B is next
        page.evaluate("()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);save()}")
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'B'
        assert page.evaluate("PATH[frontier(P())].id") == page.evaluate("PATH.find(u=>u.stage==='B').id")
        assert page.evaluate("homeWait") is None                                       # no pause
        assert page.evaluate(INVIEW, '#nownode') and page.evaluate(INVIEW, '.lrow')
    finally:
        c.close()


# #303: ✕ of the letters sheet lies over the bottom bar; the first tap closes the sheet at once, a quick second tap at the
# same place opened the word list. For 0.8 s after the sheet closed (LIT_WAIT, as CH_WAIT) the bar takes no tap.
NINE = "()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);PATH.filter(u=>u.stage==='B').slice(0,9).forEach(u=>p.stars[u.id]=3);save()}"
MID = "s=>{const r=document.querySelector(s).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2]}"
WORDS = "#nav button[onclick*=\"'dict'\"]"
CLICKS = "()=>{window.CLK=[]; addEventListener('click', e=>CLK.push(performance.now()), true)}"     # when each tap's click arrived


def open_sheet(page):
    make(page); page.evaluate(NINE)
    page.evaluate("go('home')"); page.wait_for_timeout(300)
    tap(page, '.lrow'); page.wait_for_selector('#modal .lbig'); page.wait_for_timeout(300)
    page.evaluate(CLICKS)


@pytest.mark.parametrize('w,h', [(360, 560), (800, 1280)])
def test_a_quick_second_tap_on_the_sheets_close_button_does_not_open_the_word_list(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True)
    try:
        open_sheet(page)
        x, y = page.evaluate(MID, '#modal .sendb button')
        page.touchscreen.tap(x, y)
        page.wait_for_function("!document.getElementById('modal')", timeout=3000)
        # what now lies at the place of ✕ is the tab "Words" (otherwise this test would not test the case of #303)
        assert page.evaluate("([x,y,s])=>document.elementFromPoint(x,y).closest(s)===document.querySelector(s)", [x, y, WORDS])
        page.wait_for_timeout(300 - 10)
        page.touchscreen.tap(x, y)
        page.wait_for_function("CLK.length===2", timeout=3000)
        t = page.evaluate("CLK[1]-CLK[0]")
        assert 250 < t < 800, t                                                           # the second tap came inside the 0.8 s
        settle(page); page.wait_for_timeout(200); settle(page)
        assert page.evaluate("view") == 'home' and page.locator('#modal').count() == 0
        assert page.evaluate(INVIEW, '#nownode')                                          # #283: the next lesson in view
        assert page.errors == []
    finally:
        c.close()


@pytest.mark.parametrize('w,h', [(360, 560), (800, 1280)])
def test_a_tap_on_words_a_moment_after_the_sheet_closed_opens_the_word_list(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True)
    try:
        open_sheet(page)
        tap(page, '#modal .sendb button')
        page.wait_for_function("!document.getElementById('modal')", timeout=3000)
        page.wait_for_timeout(1200)
        tap(page, WORDS)
        page.wait_for_function("view==='dict'", timeout=1000)
        assert page.evaluate("CLK[1]-CLK[0]") >= 1000 and page.errors == []
    finally:
        c.close()


@pytest.mark.parametrize('w,h', [(360, 560), (800, 1280)])
def test_without_the_letters_sheet_the_bottom_bar_takes_a_tap_at_once(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True)
    try:
        make(page); page.evaluate(NINE)
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        tap(page, WORDS); page.wait_for_timeout(50)
        assert page.evaluate("view") == 'dict'
        # another sheet (not the letters sheet) closed just before: the bar takes the next tap at once too
        page.evaluate("go('home')"); page.wait_for_timeout(300)
        page.evaluate("sheet('<p>x</p>', [['OK', 'closeModal()']])")
        tap(page, '#modal .sendb button'); page.wait_for_function("!document.getElementById('modal')", timeout=3000)
        tap(page, WORDS); page.wait_for_timeout(50)
        assert page.evaluate("view") == 'dict' and page.errors == []
    finally:
        c.close()


def test_a_device_clock_set_back_after_the_sheet_closed_does_not_leave_the_bar_dead(browser, app_url):
    """From the review of #303: the time the sheet closed is kept as long as the page lives. A phone with a wrong clock that
    gets the network time afterwards (here: one hour back) must not silence the four tabs until the app starts again."""
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 560}, has_touch=True)
    try:
        open_sheet(page)
        tap(page, '#modal .sendb button')
        page.wait_for_function("!document.getElementById('modal')", timeout=3000)
        page.wait_for_timeout(1200)
        assert page.evaluate("litAt > 0 && Date.now() - litAt >= 1000")
        page.evaluate("litAt += 3600000")                    # the same as Date.now() one hour earlier from now on
        tap(page, WORDS)
        page.wait_for_function("view==='dict'", timeout=1000)
        assert page.errors == []
    finally:
        c.close()
