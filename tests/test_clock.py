"""Issue #151: a wrong device clock (empty battery: the date says 2010) must never hide or delete a helper's unsent work.
   The app stamps helpers' work and sends with stamp() (app_core.js), which only counts up. The clock is faked with an
   offset (window.CLOCK), the Worker with a route that keeps what was sent; no network."""
import json
from conftest import open_page
from test_note_answers import served          # noqa: F401  (fixture: the app over http)

CLOCK = "(()=>{const real=Date.now.bind(Date);window.CLOCK=0;Date.now=()=>real()+window.CLOCK})()"
WIFI = "Object.defineProperty(navigator,'connection',{get:()=>({type:'wifi'})})"
CELL = "Object.defineProperty(navigator,'connection',{get:()=>({type:'cellular'})})"
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"
YEAR = 365 * 864e5

def start(browser, url, net=WIFI):
    c, pg = open_page(browser, url, service_workers='block'); c.add_init_script(CLOCK); c.add_init_script(net)
    sent = []
    def got(r):
        sent.append(json.loads(r.request.post_data)); r.fulfill(status=200, content_type='application/json', body='{"ok":true}')
    pg.route('**/send', got)
    pg.route('**/review/queue.json*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"v":1,"items":[],"done":{}}'))
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate(HELPER); pg.wait_for_timeout(300)
    return c, pg, sent

def clock(pg, where):          # 'back' = 1 Jan 2010, 'ahead' = a year ahead, 'right' = the real time
    pg.evaluate("w=>{const real=Date.now()-CLOCK;CLOCK=w==='back'?Date.UTC(2010,0,1)-real:w==='ahead'?%d:0}" % YEAR, where)

def keep(pg, id):              # what “✓ Keep” does after a recording
    pg.evaluate("async id=>{rec={id,lang:'luo',blob:new Blob(['x'],{type:'audio/webm'}),fromQueue:false};await keepRec()}", id)
    pg.wait_for_timeout(150)

def note(pg, text):            # “Feedback and ideas” in the helper area
    pg.evaluate("t=>{kmOther('helper');$('kmt').value=t;kmOtherSave('helper')}", text); pg.wait_for_timeout(100)

def send(pg):
    pg.evaluate("()=>sendAll()")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
    pg.evaluate("()=>{closeModal();go('helper')}"); pg.wait_for_timeout(600)

def new_count(pg):
    pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(600); return pg.inner_text('#sendn')

def outbox(pg):
    pg.evaluate("()=>{ctx.ob=null;go('outbox')}"); pg.wait_for_function("()=>ctx.ob", timeout=5000)
    return pg.evaluate("()=>({audio:ctx.ob.audio.map(a=>a.k),notes:ctx.ob.notes.map(n=>n.text)})")

def test_clock_back_after_a_send(browser, served):
    c, pg, sent = start(browser, served)
    note(pg, 'first'); send(pg); assert len(sent) == 1 and 'all sent' in new_count(pg)
    clock(pg, 'back')                                          # battery empty: the date says 2010
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300)
    for k in ('syl_ma', 'syl_mo', 'syl_mi'): keep(pg, k)
    note(pg, 'written in 2010')
    clock(pg, 'right')
    assert '(4 new)' in new_count(pg)
    o = outbox(pg); assert sorted(o['audio']) == ['syl_ma|luo', 'syl_mi|luo', 'syl_mo|luo'] and o['notes'] == ['written in 2010']
    send(pg); d = sent[-1]
    assert sorted(d['audio']) == ['syl_ma|luo', 'syl_mi|luo', 'syl_mo|luo'] and [n['text'] for n in d['notes']] == ['written in 2010']
    assert pg.evaluate("()=>S.notes.length") == 0 and 'all sent' in new_count(pg)
    assert pg.errors == [], pg.errors; c.close()

def test_clock_ahead_during_a_send(browser, served):
    c, pg, sent = start(browser, served)
    clock(pg, 'ahead'); note(pg, 'sent a year ahead'); send(pg)
    clock(pg, 'right')
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300); keep(pg, 'syl_ma')
    assert '(1 new)' in new_count(pg)
    send(pg); assert list(sent[-1]['audio']) == ['syl_ma|luo'] and sent[-1]['notes'] == []
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300); keep(pg, 'syl_mo')   # and it keeps counting up
    assert '(1 new)' in new_count(pg)
    assert pg.errors == [], pg.errors; c.close()

def test_note_not_in_a_send_stays(browser, served):
    c, pg, sent = start(browser, served, CELL)
    note(pg, 'in the send')
    pg.evaluate("()=>sendAll()"); pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Mobile data')", timeout=10000)
    clock(pg, 'back'); note(pg, 'written while sending'); clock(pg, 'right')     # the “Mobile data” question is still open
    pg.evaluate("()=>doSend()")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
    pg.evaluate("()=>closeModal()")
    assert [n['text'] for n in sent[-1]['notes']] == ['in the send']
    assert pg.evaluate("()=>S.notes.map(n=>n.text)") == ['written while sending']
    assert '(1 new)' in new_count(pg)
    # a file is a backup, not a send (#174): it takes no note out
    pg.evaluate("()=>{window.files=[];dl=(n,t)=>{files.push(JSON.parse(t));S.notes.push({id:'',lang:'admin',text:'during the export',ctx:'',at:stamp(),by:'Mary'});return Promise.resolve(true)}}")
    pg.evaluate("()=>exportAll(false)"); pg.wait_for_timeout(300)
    assert [n['text'] for n in pg.evaluate("()=>files[0].notes")] == ['written while sending']
    assert pg.evaluate("()=>S.notes.map(n=>n.text)") == ['written while sending', 'during the export']
    assert pg.errors == [], pg.errors; c.close()

def test_old_data_without_last_stamp(browser, served):
    c, pg, sent = start(browser, served)
    t = pg.evaluate("""async ()=>{const T=Date.now()-864e5, o=JSON.parse(localStorage.np2); delete o.lastStamp; o.lastExport=T; o.lastSend=T;   // a device that sent before
      localStorage.np2=JSON.stringify(o); const b=new Blob(['x'],{type:'audio/webm'});
      await DB.put('syl_ma|luo',{blob:b,mime:'audio/webm',ts:T-1000,by:'Mary'});      // sent before
      await DB.put('syl_mo|luo',{blob:b,mime:'audio/webm',ts:T+1000,by:'Mary'});      // not sent yet
      return T}""")
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate(HELPER)
    assert pg.evaluate("()=>S.lastStamp") is None
    assert '(1 new)' in new_count(pg)                         # counts as before
    clock(pg, 'back'); pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300); keep(pg, 'syl_mi'); clock(pg, 'right')
    assert pg.evaluate("()=>S.lastStamp") > t
    assert '(2 new)' in new_count(pg)
    send(pg); assert sorted(sent[-1]['audio']) == ['syl_mi|luo', 'syl_mo|luo']
    assert pg.errors == [], pg.errors; c.close()

def test_import_lifts_the_stamp(browser, served):
    c, pg, sent = start(browser, served)
    far = pg.evaluate("()=>Date.now()+3*864e5")
    pg.evaluate("""async far=>{const f=new File([JSON.stringify({app:'nawiri-pamoja-contrib',v:1,at:new Date().toISOString(),by:'Otieno',
      edits:{ani_dog:{luo:'guok',status:'confirmed',at:far,by:'Otieno'}},added:[],notes:[],audio:{}})],'x.txt');await importAny(f)}""", far)
    assert pg.evaluate("()=>S.edits.ani_dog.at") == far                  # imported work keeps its own stamp
    assert pg.evaluate("()=>S.lastStamp") == far and pg.evaluate("()=>stamp()") == far + 1
    assert pg.errors == [], pg.errors; c.close()
