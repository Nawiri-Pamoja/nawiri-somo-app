"""#327: Apple gives a website no way to start its installation (Safari on an iPhone or iPad never fires
   `beforeinstallprompt`), so “📲 Install on this device” never came there. In its place such a device has “📲 Install on this
   iPhone”, also on the main part of the Helpers page; a tap shows the steps by hand. Somo from the Home Screen has a storage
   of its own and starts empty, so while something waits (unsent work, the guest box) the sheet asks for that first and shows
   no steps (review of PR #328). Android and desktop keep the button after `beforeinstallprompt`."""
import pytest
from conftest import open_page
from test_games import REDRAWN
from test_helper_more import WORK

IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'
MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15'
ANDROID = 'Mozilla/5.0 (Linux; Android 13; SM-A145F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
STEPS = 'Add to Home Screen'
STANDALONE = "Object.defineProperty(Navigator.prototype,'standalone',{configurable:true,get:()=>true});"
IPAD_AS_MAC = "Object.defineProperty(Navigator.prototype,'platform',{configurable:true,get:()=>'MacIntel'});Object.defineProperty(Navigator.prototype,'maxTouchPoints',{configurable:true,get:()=>5});"
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"
INSTALL = '📲 Install on this device'

def device(browser, app_url, ua, script='', size=(390, 844)):
    c, pg = open_page(browser, app_url, user_agent=ua, has_touch=True, viewport={'width': size[0], 'height': size[1]})
    if script: c.add_init_script(script); pg.reload(); pg.wait_for_timeout(500)
    pg.evaluate(REDRAWN)            # the app's second draw (0.8 s after its start) would replace the page while it is measured
    return c, pg

def one_recording(pg):          # one unsent recording in IndexedDB, as test_keep_recordings.py makes them
    pg.evaluate("""async()=>{await DB.put('syl_ma|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Mary'});
      haveLocal.add('syl_ma|luo');RECS=null}""")

def tap_install(pg, where='#app'):
    pg.locator(where + ' .iosb').first.click(); pg.wait_for_selector('#modal .sheet'); return pg.inner_text('#modal')

@pytest.mark.parametrize('ua,script,name', [(IPHONE, '', 'iPhone'), (MAC, IPAD_AS_MAC, 'iPad')], ids=['iphone', 'ipad-as-mac'])
def test_the_button_is_there_and_shows_the_steps(browser, app_url, ua, script, name):
    c, pg = device(browser, app_url, ua, script)
    pg.evaluate(HELPER); pg.wait_for_timeout(400)
    assert pg.locator('#app .iosb').count() == 1 and pg.inner_text('#app .iosb') == '📲 Install on this ' + name      # “More ⋯” closed
    t = tap_install(pg)
    for w in ['•••', 'three lines', 'Share', STEPS, 'Open as Web App', 'It starts empty', 'type your name again', 'Not in Safari?']: assert w in t, w
    assert pg.locator('#modal li').count() == 4 and 'super-helper key' not in t
    pg.click('#modal >> text=OK'); assert pg.locator('#modal').count() == 0
    # under “More ⋯”, in the place of “Install on this device”
    pg.evaluate("()=>go('helper',{more:1})"); pg.wait_for_timeout(300)
    assert pg.locator('#app .hmorep .iosb').count() == 1 and INSTALL not in pg.inner_text('#app')
    assert STEPS in tap_install(pg, '#app .hmorep')
    assert pg.errors == [], pg.errors
    c.close()

WORK_DONE = {'recording': None, 'correction': "S.edits['ani_dog']={luo:'guok',at:stamp()}", 'note': "S.notes=[{at:stamp(),text:'an idea',lang:'en',id:''}]",
             'word': "S.added=[{id:'x_1',at:stamp(),en:'test',luo:'test',pic:''}]"}

@pytest.mark.parametrize('work', list(WORK_DONE))
def test_with_unsent_work_the_sheet_asks_to_send_first(browser, app_url, work):
    c, pg = device(browser, app_url, IPHONE)
    pg.evaluate(HELPER); pg.wait_for_timeout(400)
    # the work comes after the page was drawn: the sheet counts at the tap
    if work == 'recording': one_recording(pg)
    else: pg.evaluate("()=>{" + WORK_DONE[work] + ";save()}")
    t = tap_install(pg)
    assert 'First send your work.' in t and STEPS not in t and pg.locator('#modal li').count() == 0
    pg.click('#modal >> text=Not now'); assert pg.locator('#modal').count() == 0 and pg.evaluate('view') == 'helper'
    tap_install(pg); pg.click('#modal >> text=Review and send'); assert pg.evaluate('view') == 'outbox' and pg.locator('#modal').count() == 0
    # sent: the steps
    pg.evaluate("()=>{S.lastSend=stamp();save();go('helper')}"); pg.wait_for_timeout(400)
    assert STEPS in tap_install(pg)
    assert pg.errors == [], pg.errors
    c.close()

def test_with_a_recording_in_the_guest_box_the_sheet_asks_to_listen_first(browser, app_url):
    # on a super-helper's device for Dholuo: in no send and no file until she has kept it (#314)
    c, pg = device(browser, app_url, IPHONE)
    pg.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};save()}")
    pg.evaluate(HELPER); pg.wait_for_timeout(500)
    t = tap_install(pg); assert STEPS in t and 'super-helper key' in t                    # an empty box: the steps
    pg.click('#modal >> text=OK')
    pg.evaluate("async()=>{await GDB.put('ani_dog|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Guests'})}")
    t = tap_install(pg); assert 'First listen to what your guests recorded.' in t and STEPS not in t
    pg.click('#modal >> text=1 from guests: listen'); assert pg.evaluate('view') == 'guestbox'
    assert pg.errors == [], pg.errors
    c.close()

def test_no_button_from_the_home_screen(browser, app_url):
    c, pg = device(browser, app_url, IPHONE, STANDALONE)
    assert pg.evaluate('navigator.standalone') is True
    pg.evaluate(HELPER); pg.wait_for_timeout(400); assert 'Install' not in pg.inner_text('#app')
    pg.evaluate("()=>go('helper',{more:1})"); pg.wait_for_timeout(300)
    t = pg.inner_text('#app'); assert 'Install' not in t and 'Safari' not in t and pg.locator('.iosb').count() == 0
    assert pg.errors == [], pg.errors
    c.close()

def test_android_keeps_the_install_button(browser, app_url):
    c, pg = device(browser, app_url, ANDROID)
    pg.evaluate(HELPER); pg.wait_for_timeout(400); assert 'Install' not in pg.inner_text('#app') and 'Safari' not in pg.inner_text('#app')
    pg.evaluate("()=>go('helper',{more:1})"); pg.wait_for_timeout(300); assert 'Install' not in pg.inner_text('#app')    # no beforeinstallprompt yet: nothing
    pg.evaluate("""()=>{window.asked=0;const e=new Event('beforeinstallprompt');e.prompt=()=>{asked++};window.dispatchEvent(e)}""")
    pg.wait_for_timeout(200)
    assert INSTALL in pg.inner_text('#app') and pg.locator('.iosb').count() == 0
    pg.click('#app button >> text=Install on this device'); pg.wait_for_timeout(200)
    assert pg.evaluate('asked') == 1 and INSTALL not in pg.inner_text('#app')
    assert pg.errors == [], pg.errors
    c.close()

def test_nothing_on_the_first_screen_or_a_childs_screen(browser, app_url):
    c, pg = device(browser, app_url, IPHONE)
    one_recording(pg)
    for go in ["()=>go('who')", "()=>{ctx={av:'🐘'};mkP('en','A');go('home')}", "()=>go('me')"]:
        pg.evaluate(go); pg.wait_for_timeout(300)
        t = pg.inner_text('body'); assert 'Home Screen' not in t and 'Install' not in t, go
    assert pg.errors == [], pg.errors
    c.close()

@pytest.mark.parametrize('size', [(320, 568), (360, 560)])
def test_the_work_buttons_keep_their_place_and_the_sheet_fits(browser, app_url, size):
    def places(pg): return [pg.locator('#app .hl button', has_text=w).bounding_box() for w in WORK]
    c, pg = device(browser, app_url, ANDROID, size=size); pg.evaluate(HELPER); pg.wait_for_timeout(400); before = places(pg); c.close()
    c, pg = device(browser, app_url, IPHONE, size=size); pg.evaluate(HELPER); pg.wait_for_timeout(400)
    assert places(pg) == before and all(before)
    assert pg.evaluate("()=>document.documentElement.scrollWidth") <= size[0]
    tap_install(pg)                                       # title, every step and OK without scrolling
    m = pg.evaluate("""()=>{const s=document.querySelector('#modal .sheet'),b=[...s.querySelectorAll('.tt,li,.sendb .btn')].map(e=>e.getBoundingClientRect());
      return {scroll:s.scrollHeight-s.clientHeight, top:Math.min(...b.map(r=>r.top)), bottom:Math.max(...b.map(r=>r.bottom)), right:Math.max(...b.map(r=>r.right))}}""")
    assert m['scroll'] <= 1 and m['top'] >= 0 and m['bottom'] <= size[1] and m['right'] <= size[0], m
    assert pg.errors == [], pg.errors
    c.close()
