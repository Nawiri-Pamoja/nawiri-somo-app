"""#175: the microphone was refused once on a shared device. Children then get no 🎙️ and no toast (the speak-after-me
   screen works as without a microphone); helpers get a calm card with the way to allow it and “↻ Try again” instead of
   “● Record”. getUserMedia and navigator.permissions.query are stubbed (init script); MIC.err = the error getUserMedia
   rejects with ('' = Chrome's fake microphone), MIC.perm = the Permissions API's answer, MIC.noperm = no Permissions API."""
from conftest import open_page

STUB = """window.MIC=Object.assign({err:'',perm:'prompt',noperm:false,calls:0},%s);
(()=>{const md=navigator.mediaDevices, real=md.getUserMedia.bind(md);
  md.getUserMedia=c=>{MIC.calls++; return MIC.err?Promise.reject(new DOMException('refused',MIC.err)):real(c)};
  if(MIC.noperm){try{Object.defineProperty(Navigator.prototype,'permissions',{get:()=>undefined,configurable:true})}catch(e){}return}
  const q=navigator.permissions.query.bind(navigator.permissions);
  navigator.permissions.query=d=>d&&d.name==='microphone'?Promise.resolve({get state(){return MIC.perm},onchange:null}):q(d)})();"""
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('recorder',{lang:'luo',sc:'syl'})}"
SAY = "()=>{ctx={av:'🦁'};mkP('en','A');startSession(PATH[0],[{t:'say',it:I('ani_dog')},{t:'say',it:I('ani_cat')}])}"

def opened(browser, app_url, cfg):
    import json
    c, pg = open_page(browser, app_url); c.add_init_script(STUB % json.dumps(cfg)); pg.reload(); pg.wait_for_timeout(600)
    return c, pg

def mic_btn(pg): return pg.locator('#app .bigspk.rec').count()
def toast(pg): return pg.evaluate("()=>{const t=document.getElementById('toast');return t.style.display==='block'?t.textContent:''}")
def card(pg): return pg.locator('#app .miccard').count()
def record_btn(pg): return pg.locator('#app button', has_text='● Record').count()

def test_denied_child_has_no_mic_and_helper_gets_the_card(browser, app_url):
    c, pg = opened(browser, app_url, {'err': 'NotAllowedError', 'perm': 'denied'})
    try:
        assert pg.evaluate("()=>micState()") == 'denied'
        pg.evaluate(SAY); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>view==='ses'&&cur().t") == 'say'
        assert mic_btn(pg) == 0 and toast(pg) == ''                        # 🔊 and ✓ only, as without a microphone
        assert pg.locator('#app .sayrow .bigspk').count() == 1
        assert 'permission' not in pg.inner_text('#app').lower() and card(pg) == 0   # children never see text about it
        pg.evaluate("()=>X.sayNext()"); pg.wait_for_timeout(100)
        assert mic_btn(pg) == 0 and toast(pg) == ''
        # the helper on the same device: the card instead of “● Record”, never red
        pg.evaluate("()=>{stopSound();go('who')}"); pg.evaluate(HELPER); pg.wait_for_timeout(200)
        assert card(pg) == 1 and record_btn(pg) == 0
        t = pg.inner_text('#app .miccard')
        assert 'The microphone is switched off for Somo on this device' in t and 'Site settings' in t and 'Allow' in t
        assert pg.locator('#app .miccard button', has_text='↻ Try again').count() == 1
        bg = pg.eval_on_selector('#app .miccard', "e=>getComputedStyle(e).backgroundColor")
        assert bg == 'rgb(253, 231, 199)', bg                              # the calm orange of the recording hints
        assert pg.locator('#app button', has_text='Skip').count() == 1     # the helper can still go on
        # the word sheet: one card for both languages, no “● Record”
        pg.evaluate("()=>openEdit('ani_dog')"); pg.wait_for_timeout(150)
        assert pg.locator('#recbox .miccard').count() == 1 and pg.locator('#recbox button', has_text='● Record').count() == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_try_again_records_when_the_microphone_is_allowed(browser, app_url):
    c, pg = opened(browser, app_url, {'err': 'NotAllowedError', 'perm': 'denied'})
    try:
        pg.evaluate(HELPER); pg.wait_for_timeout(200)
        assert card(pg) == 1
        n = pg.evaluate("()=>MIC.calls")
        pg.locator('#app .miccard button').click(); pg.wait_for_timeout(300)   # still refused: the card stays, no toast
        assert pg.evaluate("()=>MIC.calls") == n + 1 and card(pg) == 1 and toast(pg) == ''
        pg.evaluate("()=>{MIC.err=''}")                                     # the helper allowed it in the site settings
        pg.locator('#app .miccard button').click(); pg.wait_for_timeout(900)
        assert pg.evaluate("()=>rec&&rec.state") == 'recording' and pg.evaluate("()=>micState()") == 'ok'
        assert card(pg) == 0 and pg.locator('#app button', has_text='■ Stop').count() == 1
        pg.evaluate("()=>stopRec()"); pg.wait_for_timeout(600)              # the flow as before: listen back, Keep, Again
        assert pg.evaluate("()=>rec.state") == 'pending' and pg.locator('#app button', has_text='Keep').count() == 1   # ✓ Keep, or Keep anyway after a hint
        pg.evaluate("()=>cancelRec()")
        # the word sheet's “↻ Try again” only asks: “● Record” comes back
        pg.evaluate("()=>{MIC.err='NotAllowedError';startRec('syl_ma','luo')}"); pg.wait_for_timeout(300)
        assert pg.evaluate("()=>micState()") == 'denied'
        pg.evaluate("()=>{MIC.err='';openEdit('ani_dog')}"); pg.wait_for_timeout(150)
        assert pg.locator('#recbox .miccard').count() == 1
        pg.locator('#recbox .miccard button').click(); pg.wait_for_timeout(500)
        assert pg.locator('#recbox .miccard').count() == 0 and pg.locator('#recbox button', has_text='● Record').count() == 2
        assert pg.evaluate("()=>rec") is None                                # nothing recorded by itself
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_other_errors_say_what_is_wrong(browser, app_url):
    c, pg = opened(browser, app_url, {'err': 'NotFoundError'})
    try:
        pg.evaluate(HELPER); pg.wait_for_timeout(200)
        for err, msg in [('NotFoundError', 'No microphone found on this device'),
                         ('NotReadableError', 'The microphone is in use by another app'),
                         ('AbortError', 'Please allow the microphone')]:
            pg.evaluate("e=>{MIC.err=e;toast('');startRec('syl_ma','luo')}", err); pg.wait_for_timeout(200)
            assert toast(pg) == msg, (err, toast(pg))
            assert pg.evaluate("()=>micState()") == 'ok' and card(pg) == 0 and record_btn(pg) == 1
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_without_permissions_api_the_first_refusal_hides_the_mic(browser, app_url):
    c, pg = opened(browser, app_url, {'err': 'NotAllowedError', 'noperm': True})
    try:
        assert pg.evaluate("()=>navigator.permissions") is None
        assert pg.evaluate("()=>micState()") == 'ok'
        pg.evaluate(SAY); pg.wait_for_timeout(200)
        assert mic_btn(pg) == 1
        pg.locator('#app .bigspk.rec').click(); pg.wait_for_timeout(300)   # the child refuses: drawn again without 🎙️
        assert mic_btn(pg) == 0 and toast(pg) == '' and pg.evaluate("()=>micState()") == 'denied'
        assert pg.locator('#app .sayrow .bigspk').count() == 1
        pg.evaluate("()=>X.sayNext()"); pg.wait_for_timeout(100)            # the next speak-after-me screen too
        assert pg.evaluate("()=>cur().t") == 'say' and mic_btn(pg) == 0
        assert pg.errors == [], pg.errors
    finally: c.close()

def test_working_microphone_is_unchanged(page):
    assert page.evaluate("()=>micState()") == 'ok'
    page.evaluate(SAY); page.wait_for_timeout(200)
    assert mic_btn(page) == 1
    page.locator('#app .bigspk.rec').click(); page.wait_for_timeout(600)
    assert page.evaluate("()=>cur().st.state") == 'rec' and page.evaluate("()=>micState()") == 'ok'
    page.evaluate("()=>cancelSayRec()")
