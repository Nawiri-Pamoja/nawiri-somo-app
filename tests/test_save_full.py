"""#154: a full phone. Devices used only by children also ask the browser to keep their storage (navigator.storage.persist(),
   stubbed as in test_keep_recordings.py) when a profile is made and when a lesson ends. When localStorage refuses np2
   (Storage.prototype.setItem throwing), the adults' pages say so at the top, a helper's save never says “Saved ✓”, and
   “✓ Keep” on a full storage says what to do. Children's screens show nothing. The next good save clears it."""
import pytest
from conftest import open_page

STORAGE = """window.ST={persisted:false, grant:false, asked:0};
Object.defineProperty(navigator,'storage',{configurable:true,value:{
  persisted:async()=>ST.persisted, persist:async()=>{ST.asked++;return ST.grant},
  estimate:async()=>({quota:5e9, usage:2e6})}});"""
NOSTORAGE = "Object.defineProperty(navigator,'storage',{configurable:true,value:undefined});"
FULL = "()=>{window.SI=window.SI||Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError')}}"
ROOM = "()=>{Storage.prototype.setItem=window.SI}"
MKP = "()=>{go('newp');ctx.av='🦁';ctx.name='Ann';mkP('en','A')}"
FINISH = """()=>{const u=PATH.find(x=>x.stage==='A');
  ses={u, q:[], i:0, right:10, graded:10, miss:{}, seen:{}, kept:0, fast:0, ins:{}}; finishSession()}"""
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"
LEARN = "⚠ This phone is full: progress may not be saved. Make some space."
TEXTS = "⚠ This phone is full: your texts may not be saved. Make some space."
NOTSAVED = "⚠ Not saved: this phone is full"

def page_with(browser, app_url, script):
    c, pg = open_page(browser, app_url); c.add_init_script(script); pg.reload(); pg.wait_for_timeout(600)
    return c, pg

def text(pg): return pg.inner_text('body')
def toast(pg): return pg.inner_text('#toast') if pg.is_visible('#toast') else ''

def test_persist_asked_when_a_profile_is_made_and_a_lesson_ends(browser, app_url):
    c, pg = page_with(browser, app_url, STORAGE)
    assert pg.evaluate('ST.asked') == 0
    pg.evaluate(MKP); pg.wait_for_timeout(200)
    assert pg.evaluate('ST.asked') == 1                       # persisted() was false: asked, no prompt
    pg.evaluate(FINISH); pg.wait_for_timeout(200)
    assert pg.evaluate('ST.asked') == 2 and pg.evaluate('STORE.persisted') is False
    pg.evaluate("()=>{ST.persisted=true}"); pg.evaluate(FINISH); pg.wait_for_timeout(200)
    assert pg.evaluate('ST.asked') == 2 and pg.evaluate('STORE.persisted') is True   # kept already: not asked again
    assert pg.errors == [], pg.errors; c.close()

def test_no_navigator_storage_no_error(browser, app_url):
    c, pg = page_with(browser, app_url, NOSTORAGE)
    assert pg.evaluate('navigator.storage') is None
    pg.evaluate(MKP); pg.wait_for_timeout(200); pg.evaluate(FINISH); pg.wait_for_timeout(300)
    assert pg.evaluate('view') == 'res' and pg.evaluate('STORE.persisted') is None
    assert pg.errors == [], pg.errors; c.close()

def test_learners_page_says_the_phone_is_full_children_see_nothing(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate(MKP); pg.wait_for_timeout(200)
    assert pg.evaluate('SAVEFAIL') is False
    pg.evaluate(FULL); pg.evaluate(FINISH); pg.wait_for_timeout(300)
    assert pg.evaluate('SAVEFAIL') is True and pg.evaluate('view') == 'res'
    for v in ['res', 'home', 'games', 'me', 'dict', 'who']:   # the child's screens: no line, no word of it
        pg.evaluate("v=>go(v)", v); pg.wait_for_timeout(150)
        assert 'phone is full' not in text(pg) and pg.locator('.fullw').count() == 0, v
    pg.evaluate("()=>{pickP(S.profiles[0].id);learnOK=true;go('learners')}"); pg.wait_for_timeout(200)
    line = pg.locator('#app > .fullw')
    assert line.count() == 1 and line.inner_text() == LEARN
    assert pg.evaluate("document.querySelector('#app').firstElementChild.classList.contains('fullw')")   # at the top
    pg.evaluate(ROOM); pg.evaluate("()=>{save();render()}"); pg.wait_for_timeout(150)
    assert pg.evaluate('SAVEFAIL') is False and pg.locator('.fullw').count() == 0 and 'phone is full' not in text(pg)
    assert pg.errors == [], pg.errors; c.close()

def test_helpers_save_says_not_saved_and_the_line_shows(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate(HELPER); pg.wait_for_timeout(300)
    assert pg.locator('.fullw').count() == 0
    pg.evaluate(FULL)
    pg.evaluate("()=>{openEdit('ani_dog');$('eluo').value='guok 2?';saveEdit()}"); pg.wait_for_timeout(100)
    assert toast(pg) == NOTSAVED and 'Saved ✓' not in toast(pg)
    assert pg.evaluate("S.edits.ani_dog.luo") == 'guok 2?'     # nothing is dropped: still in memory
    line = pg.locator('#app > .fullw'); assert line.count() == 1 and line.inner_text() == TEXTS   # the Helpers page
    pg.evaluate("()=>{openEdit('ani_cat');$('enote').value='a note';saveEdit()}"); pg.wait_for_timeout(100)
    assert toast(pg) == NOTSAVED                               # a note on the word sheet
    pg.evaluate("()=>{kmOther('helper');$('kmt').value='an idea';kmOtherSave('helper')}"); pg.wait_for_timeout(100)
    assert toast(pg) == NOTSAVED                               # feedback and ideas
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(200)       # the plan
    assert pg.locator('#app > .fullw').inner_text() == TEXTS
    pg.evaluate("()=>go('recorder',{lang:'luo',sc:'syl'})"); pg.wait_for_timeout(200)   # an entry
    assert pg.locator('#app > .fullw').inner_text() == TEXTS
    pg.evaluate("()=>go('who')"); pg.wait_for_timeout(150)
    assert pg.locator('.fullw').count() == 0                  # the main menu: nothing
    pg.evaluate(ROOM); pg.evaluate(HELPER); pg.wait_for_timeout(200)
    pg.evaluate("()=>{openEdit('ani_dog');$('eluo').value='guok 3?';saveEdit()}"); pg.wait_for_timeout(100)
    assert toast(pg) == 'Saved ✓' and pg.locator('.fullw').count() == 0
    assert pg.evaluate("JSON.parse(localStorage.getItem('np2')).edits.ani_dog.luo") == 'guok 3?'
    assert pg.errors == [], pg.errors; c.close()

def test_review_answer_says_not_saved(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate("""()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};S.rev.ans={};helper=true;
      REVQ=[{q:'edit:ani_dog',kind:'edit',lang:'luo',id:'ani_dog',now:'',opts:[{c:'cccccccccccc',by:'Helper 1',at:5,luo:'guok 2'}]}];go('rev',{})}""")
    pg.wait_for_timeout(200); pg.evaluate(FULL)
    pg.evaluate("()=>{ctx.q='edit:ani_dog';ctx.ql='luo';revAnswer('pick','cccccccccccc')}"); pg.wait_for_timeout(100)
    assert toast(pg) == NOTSAVED and pg.evaluate("S.rev.ans.cccccccccccc.a") == 'ok'
    assert pg.errors == [], pg.errors; c.close()

def test_keep_on_a_full_storage_says_what_to_do(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate(HELPER); pg.evaluate("()=>go('recorder',{lang:'luo',sc:'syl'})"); pg.wait_for_timeout(200)
    pg.evaluate("""async()=>{window.PUT=DB.put;DB.put=async()=>{throw new DOMException('full','QuotaExceededError')};
      rec={id:'syl_ma',lang:'luo',blob:new Blob(['x'],{type:'audio/webm'}),state:'pending',fromQueue:true};await keepRec()}""")
    pg.wait_for_timeout(100)
    assert toast(pg) == 'Could not save: the phone is full. Make space, then tap ✓ Keep again.'
    assert pg.evaluate('rec && rec.id') == 'syl_ma'           # the clip stays on the screen
    pg.wait_for_timeout(3500)
    assert toast(pg).startswith('Could not save: the phone is full')   # 14 words: it stays longer than the usual 2.6 s
    pg.evaluate("async()=>{DB.put=window.PUT;await keepRec()}"); pg.wait_for_timeout(200)
    assert toast(pg) == 'Saved 🎙️ ✓' and pg.evaluate('rec') is None
    assert pg.errors == [], pg.errors; c.close()

def test_confirming_an_entry_says_not_saved(browser, app_url):   # review of #154: "✓ Correct" went on to the next entry without a word
    c, pg = open_page(browser, app_url)
    pg.evaluate(HELPER); pg.evaluate("()=>go('check',{})"); pg.wait_for_timeout(200)
    assert pg.evaluate("()=>view") == 'check'
    pg.evaluate(FULL); pg.evaluate("()=>confirmIt('ani_dog')"); pg.wait_for_timeout(100)
    assert toast(pg) == NOTSAVED and pg.evaluate("S.edits.ani_dog.status") == 'confirmed'
    pg.evaluate(ROOM); pg.evaluate("()=>confirmIt('ani_cat')"); pg.wait_for_timeout(100)
    assert toast(pg) in ('', NOTSAVED) and pg.evaluate("SAVEFAIL") is False            # with room again: saved, no new warning
    assert 'ani_cat' in pg.evaluate("JSON.parse(localStorage.np2).edits")
    assert pg.errors == [], pg.errors; c.close()

def test_a_failed_request_gives_its_reason(browser, app_url):
    """review of #154: `DB.tx()` rejected with `t.error`, which is null when a request fails before the transaction aborts,
    so "✓ Keep" could not see a QuotaExceededError reported at the request. Shown with a request that always fails."""
    c, pg = open_page(browser, app_url)
    r = pg.evaluate("""async()=>{ try { await DB.tx('readwrite', s => { s.add(1, 'zz_test'); return s.add(2, 'zz_test'); }); return 'no error'; }
      catch (e) { return e && e.name; } finally { try { await DB.del('zz_test'); } catch (e) {} }}""")
    assert r == 'ConstraintError', r
    assert pg.errors == [], pg.errors; c.close()
