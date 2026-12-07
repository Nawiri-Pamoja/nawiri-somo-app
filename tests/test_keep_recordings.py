"""#100: unsent recordings stay safe on big recording days.
   The app asks the browser to keep its storage (navigator.storage.persist(), stubbed here), the helper area warns when
   the storage is not kept or nearly full, and the recorder offers “📤 Send now” from 30 unsent recordings when online."""
import pytest
from conftest import open_page

# a fake navigator.storage: window.ST counts persist() calls and sets what persisted()/estimate() answer
STORAGE = """window.ST={persisted:false, grant:false, free:5e9, asked:0};
Object.defineProperty(navigator,'storage',{configurable:true,value:{
  persisted:async()=>ST.persisted, persist:async()=>{ST.asked++;return ST.grant},
  estimate:async()=>({quota:ST.free+2e6, usage:2e6})}});"""
NOSTORAGE = "Object.defineProperty(navigator,'storage',{configurable:true,value:undefined});"
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"

def fake_recs(pg, n):           # n unsent recordings in IndexedDB (the recorder reads them again)
    pg.evaluate("""async n=>{const ids=KIND.syl.concat(KIND.w).map(i=>i.id).slice(0,n);
      for(const id of ids){await DB.put(id+'|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:Date.now(),by:'Mary'});haveLocal.add(id+'|luo')}
      RECS=null}""", n)

def keep_one(pg, id='syl_ma'):  # what “✓ Keep” does after a recording
    pg.evaluate("async id=>{rec={id,lang:'luo',blob:new Blob(['x'],{type:'audio/webm'}),fromQueue:false};await keepRec()}", id)
    pg.wait_for_timeout(200)

def page_with(browser, app_url, script):
    c, pg = open_page(browser, app_url); c.add_init_script(script); pg.reload(); pg.wait_for_timeout(600)
    return c, pg

def test_persist_asked_in_helper_area_and_after_keeping(browser, app_url):
    c, pg = page_with(browser, app_url, STORAGE)
    assert pg.evaluate('ST.asked') == 0                       # never asked before a helper comes
    pg.evaluate(HELPER); pg.wait_for_timeout(400)
    assert pg.evaluate('ST.asked') >= 1                       # (the helper area may draw itself again)
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300)
    n = pg.evaluate('ST.asked'); keep_one(pg); assert pg.evaluate('ST.asked') == n + 1
    pg.evaluate("()=>{ST.persisted=true;STORE.persisted=null}"); keep_one(pg, 'syl_mo')
    assert pg.evaluate('ST.asked') == n + 1 and pg.evaluate('STORE.persisted') is True   # already kept: no new request
    keep_one(pg, 'syl_mi'); pg.evaluate(HELPER); pg.wait_for_timeout(300)
    assert pg.evaluate('ST.asked') == n + 1
    assert pg.errors == [], pg.errors; c.close()

def test_no_navigator_storage(browser, app_url):
    c, pg = page_with(browser, app_url, NOSTORAGE)
    assert pg.evaluate('navigator.storage') is None
    pg.evaluate(HELPER); pg.wait_for_timeout(300); fake_recs(pg, 3)
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300); keep_one(pg, 'abc_a')
    pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(600)
    assert '4 new' in pg.inner_text('#sendn')                 # the send button works as before
    assert pg.inner_text('#keepw') == '' and not pg.is_visible('#keepw')   # just without the line
    assert pg.errors == [], pg.errors; c.close()

@pytest.mark.parametrize('persisted,free,warn', [(False, 5e9, True), (True, 20e6, True), (True, 5e9, False)])
def test_line_and_warning_under_send_button(browser, app_url, persisted, free, warn):
    c, pg = page_with(browser, app_url, STORAGE)
    pg.evaluate("([p,f])=>{ST.persisted=p;ST.free=f}", [persisted, free])
    pg.evaluate(HELPER); pg.wait_for_timeout(600)
    assert pg.inner_text('#keepw') == ''                      # nothing unsent: no line
    fake_recs(pg, 2); pg.evaluate("()=>render()"); pg.wait_for_timeout(600)
    t = pg.inner_text('#keepw')
    assert '📤 2 recordings not sent yet' in t
    assert ('⚠ Send soon: this phone may delete unsent recordings when it is full.' in t) == warn, t
    assert pg.errors == [], pg.errors; c.close()

def test_send_now_in_recorder_from_30_and_only_online(browser, app_url):
    c, pg = page_with(browser, app_url, STORAGE)
    pg.evaluate(HELPER); pg.wait_for_timeout(300)
    fake_recs(pg, 29); pg.evaluate("()=>go('recorder',{lang:'en'})"); pg.wait_for_timeout(500)
    assert pg.evaluate('recsUnsent()') == 29 and 'Send now' not in pg.inner_text('#app')
    pg.evaluate("()=>go('recorder',{lang:'luo',sc:'syl'})"); pg.wait_for_timeout(300); keep_one(pg, 'abc_a')   # the 30th
    assert pg.evaluate('recsUnsent()') == 30
    pill = pg.locator('button.sendnow'); assert pill.count() == 1 and pill.inner_text() == '📤 Send now (30)'
    assert pg.locator('button.small-link', has_text='Helpers').count() == 1   # next to ‹ Helpers
    assert pg.locator('.recline button', has_text='Record').count() >= 1      # recording goes on
    c.set_offline(True); pg.wait_for_timeout(300)
    assert pg.locator('button.sendnow').count() == 0          # offline: no pill
    c.set_offline(False); pg.wait_for_timeout(300)
    assert pg.locator('button.sendnow').count() == 1
    pg.evaluate("()=>{window.sendAll=()=>{window.SENT=(window.SENT||0)+1}}")   # no real send from a test
    pg.locator('button.sendnow').click(); pg.wait_for_timeout(100)
    assert pg.evaluate('window.SENT') == 1                    # opens the send flow
    pg.evaluate("()=>{S.lastExport=Date.now();save();render()}"); pg.wait_for_timeout(200)
    assert pg.locator('button.sendnow').count() == 0          # all sent: gone
    assert pg.errors == [], pg.errors; c.close()
