"""#327: Safari on an iPhone or iPad never fires `beforeinstallprompt`, so “📲 Install on this device” never came there.
   Where the button would be (Helpers → “More ⋯”) such a device shows a hint (Share → “Add to Home Screen”) while Somo
   does not run from the Home Screen. Somo from the Home Screen has a storage of its own and starts empty, so with unsent
   work the steps are nowhere: the hint asks to send first, also on the main part, directly above “More ⋯” (review of
   PR #328). Android and desktop keep the button after `beforeinstallprompt`."""
import pytest
from conftest import open_page
from test_games import REDRAWN
from test_helper_more import WORK

IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'
MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15'
ANDROID = 'Mozilla/5.0 (Linux; Android 13; SM-A145F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
HINT = '📲 On an iPhone or iPad: tap Share, then “Add to Home Screen”. From then on open Somo with the new icon: it starts empty there, and your work there is kept.'
SEND = '📲 On an iPhone or iPad: please send your work soon (📤). The browser may delete it after some days without a visit. When everything is sent, “More ⋯” shows how to add Somo to the Home Screen.'
STEPS = 'tap Share'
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

def main_part(pg): return pg.inner_text('#app')        # with “More ⋯” closed

def more_part(pg):
    pg.evaluate("()=>go('helper',{more:1})"); pg.wait_for_timeout(300)
    return pg.inner_text('#app .hmorep')

@pytest.mark.parametrize('ua,script', [(IPHONE, ''), (MAC, IPAD_AS_MAC)], ids=['iphone', 'ipad-as-mac'])
def test_hint_instead_of_the_button(browser, app_url, ua, script):
    c, pg = device(browser, app_url, ua, script)
    pg.evaluate(HELPER); pg.wait_for_timeout(400)
    assert HINT not in main_part(pg) and pg.locator('#iosm').count() == 1       # nothing unsent: not on the main part
    t = more_part(pg)
    assert HINT in t and INSTALL not in pg.inner_text('#app')
    assert pg.locator('#app .hmorep .iosh').count() == 1 and pg.locator('#app .hmorep .iosh button').count() == 0
    # with one unsent recording: no steps anywhere (they would lead away from that work), “send first” on the main part, directly above “More ⋯”
    one_recording(pg); pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(500)
    assert '1 new' in pg.inner_text('#sendn') and SEND in main_part(pg)
    assert pg.evaluate("()=>document.querySelector('#app .hmore').previousElementSibling.id") == 'iosm'
    assert pg.evaluate("()=>$('iosm').textContent.trim()") == SEND
    pg.evaluate("()=>render()"); pg.wait_for_timeout(500); assert SEND in main_part(pg)             # a switch: still there
    assert SEND in more_part(pg) and pg.locator('#app .iosh').count() == 2                          # main part and “More ⋯”
    assert STEPS not in pg.inner_text('#app')
    # sent: gone from the main part, the steps under “More ⋯”
    pg.evaluate("()=>{S.lastSend=stamp();save();go('helper')}"); pg.wait_for_timeout(500)
    assert pg.locator('#app .iosh').count() == 0 and HINT in more_part(pg) and SEND not in pg.inner_text('#app')
    assert pg.errors == [], pg.errors
    c.close()

@pytest.mark.parametrize('work', ["S.edits['ani_dog']={luo:'guok',at:stamp()}", "S.notes=[{at:stamp(),text:'an idea',lang:'en',id:''}]"], ids=['correction', 'note'])
def test_no_steps_with_other_unsent_work(browser, app_url, work):
    c, pg = device(browser, app_url, IPHONE)
    pg.evaluate("()=>{" + work + ";save()}"); pg.evaluate(HELPER); pg.wait_for_timeout(500)
    assert SEND in main_part(pg) and SEND in more_part(pg) and STEPS not in pg.inner_text('#app')
    assert pg.errors == [], pg.errors
    c.close()

def test_no_steps_before_the_count_is_known(browser, app_url):
    c, pg = device(browser, app_url, IPHONE)
    pg.evaluate("()=>{sendCount=async()=>{}}"); pg.evaluate(HELPER); pg.wait_for_timeout(300)
    assert pg.locator('#app .iosh').count() == 0                    # the main part claims nothing yet
    assert STEPS not in more_part(pg) and SEND in pg.inner_text('#app .hmorep')
    assert pg.errors == [], pg.errors
    c.close()

def test_no_steps_with_a_recording_in_the_guest_box(browser, app_url):
    # on a super-helper's device for Dholuo: in no send and no file until she has kept it (#314), so sendCount() does not see it
    c, pg = device(browser, app_url, IPHONE)
    pg.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};save()}")
    pg.evaluate(HELPER); pg.wait_for_timeout(500); assert HINT in more_part(pg)            # an empty box: the steps
    pg.evaluate("async()=>{await GDB.put('ani_dog|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:stamp(),by:'Guests'})}")
    pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(500)
    assert '1 from guests' in main_part(pg) and SEND in main_part(pg)
    assert SEND in more_part(pg) and STEPS not in pg.inner_text('#app')
    assert pg.errors == [], pg.errors
    c.close()

def test_no_hint_from_the_home_screen(browser, app_url):
    c, pg = device(browser, app_url, IPHONE, STANDALONE)
    assert pg.evaluate('navigator.standalone') is True
    one_recording(pg); pg.evaluate(HELPER); pg.wait_for_timeout(500)
    assert '1 new' in pg.inner_text('#sendn') and pg.locator('#iosm').count() == 0
    more_part(pg); t = pg.inner_text('#app')
    assert 'iPhone' not in t and INSTALL not in t and pg.locator('.iosh').count() == 0
    assert pg.errors == [], pg.errors
    c.close()

def test_android_keeps_the_install_button(browser, app_url):
    c, pg = device(browser, app_url, ANDROID)
    one_recording(pg); pg.evaluate(HELPER); pg.wait_for_timeout(500)
    assert pg.locator('#iosm').count() == 0 and HINT not in main_part(pg)
    assert HINT not in more_part(pg) and INSTALL not in pg.inner_text('#app')        # no beforeinstallprompt yet: nothing
    pg.evaluate("""()=>{window.asked=0;const e=new Event('beforeinstallprompt');e.prompt=()=>{asked++};window.dispatchEvent(e)}""")
    pg.wait_for_timeout(200)
    assert INSTALL in pg.inner_text('#app') and HINT not in pg.inner_text('#app')
    pg.click('#app button >> text=Install on this device'); pg.wait_for_timeout(200)
    assert pg.evaluate('asked') == 1 and INSTALL not in pg.inner_text('#app')
    assert pg.errors == [], pg.errors
    c.close()

def test_no_hint_on_the_first_screen_or_a_childs_screen(browser, app_url):
    c, pg = device(browser, app_url, IPHONE)
    one_recording(pg)
    for go in ["()=>go('who')", "()=>{ctx={av:'🐘'};mkP('en','A');go('home')}", "()=>go('me')"]:
        pg.evaluate(go); pg.wait_for_timeout(300)
        t = pg.inner_text('body'); assert 'Home Screen' not in t and 'Install' not in t, go
    assert pg.errors == [], pg.errors
    c.close()

@pytest.mark.parametrize('size', [(320, 568), (360, 560)])
def test_the_work_buttons_keep_their_place(browser, app_url, size):
    c, pg = device(browser, app_url, IPHONE, size=size)
    def places():
        return [pg.locator('#app .hl button', has_text=w).bounding_box() for w in WORK]
    pg.evaluate(HELPER); pg.wait_for_timeout(500)
    before = places(); assert pg.locator('#app .iosh').count() == 0
    one_recording(pg); pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(500)
    assert pg.locator('#app .iosh').count() == 1
    assert places() == before
    for b in before: assert b and b['x'] >= 0 and b['x'] + b['width'] <= size[0], b
    assert pg.evaluate("()=>document.documentElement.scrollWidth") <= size[0]
    more_part(pg); assert pg.evaluate("()=>document.documentElement.scrollWidth") <= size[0]
    assert pg.errors == [], pg.errors
    c.close()
