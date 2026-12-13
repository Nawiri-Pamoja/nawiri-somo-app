"""Issue #174: “💾 Save as a file” is a backup, not a send. Two marks: S.lastSend (only a send the Worker confirmed moves
   it; “new” and “not sent yet” are measured against it) and S.lastFile (a file holds everything newer than the last file,
   also what was sent already, and moves only this mark). The end of a block in the recording plan shows what is not sent
   yet. The Worker is faked with a route that keeps what was sent (and can fail); the download is stubbed; no network."""
import json
from conftest import open_page
from test_note_answers import served          # noqa: F401  (fixture: the app over http)

WIFI = "Object.defineProperty(navigator,'connection',{get:()=>({type:'wifi'})})"
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"
FILES = """()=>{window.files=[];dl=(n,t)=>{files.push(JSON.parse(t));return Promise.resolve(true)};
  window.toasts=[];const t=toast;toast=m=>{toasts.push(m);t(m)}}"""

def start(browser, url):
    c, pg = open_page(browser, url, service_workers='block'); c.add_init_script(WIFI)
    sent, fail = [], {'n': 0}
    def got(r):
        if fail['n']:
            fail['n'] -= 1; return r.fulfill(status=500, content_type='application/json', body='{"ok":false}')
        sent.append(json.loads(r.request.post_data)); r.fulfill(status=200, content_type='application/json', body='{"ok":true}')
    pg.route('**/send', got)
    pg.route('**/review/queue.json*', lambda r: r.fulfill(status=200, content_type='application/json', body='{"v":1,"items":[],"done":{}}'))
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate(HELPER); pg.wait_for_timeout(300); pg.evaluate(FILES)
    return c, pg, sent, fail

def keep(pg, *ids):            # what “✓ Keep” does after a recording
    pg.evaluate("()=>go('recorder',{lang:'luo'})"); pg.wait_for_timeout(300)
    for id in ids:
        pg.evaluate("async id=>{rec={id,lang:'luo',blob:new Blob(['x'],{type:'audio/webm'}),fromQueue:false};await keepRec()}", id)
        pg.wait_for_timeout(150)

def note(pg, text):            # “Feedback and ideas” in the helper area
    pg.evaluate("t=>{kmOther('helper');$('kmt').value=t;kmOtherSave('helper')}", text); pg.wait_for_timeout(100)

def sheet(pg): return pg.evaluate("()=>($('modal')||{}).innerText||''")

def send(pg):
    pg.evaluate("()=>sendAll()")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
    pg.evaluate("()=>{closeModal();afterSend()}"); pg.wait_for_timeout(300)

def save_file(pg):
    pg.evaluate("()=>exportAll(false)"); pg.wait_for_timeout(400)

def new_count(pg):
    pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(600); return pg.inner_text('#sendn')

THREE = ['syl_ma|luo', 'syl_mi|luo', 'syl_mo|luo']

def test_file_then_send(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma', 'syl_mo', 'syl_mi'); note(pg, 'before the file')
    save_file(pg)
    assert pg.evaluate("()=>files.length") == 1 and sorted(pg.evaluate("()=>Object.keys(files[0].audio)")) == THREE
    assert pg.evaluate("()=>toasts[toasts.length-1]") == '💾 File saved ✓'
    assert '(4 new)' in new_count(pg)                                  # the file sent nothing
    pg.evaluate("()=>go('helper',{more:1})"); assert '💾 Last file: ' in pg.inner_text('#app')      # under “More ⋯” (#312)
    send(pg); d = sent[-1]
    assert sorted(d['audio']) == THREE and [n['text'] for n in d['notes']] == ['before the file']
    assert 'all sent' in new_count(pg) and pg.evaluate("()=>S.notes.length") == 0
    assert pg.errors == [], pg.errors; c.close()

def test_send_then_file(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma', 'syl_mo', 'syl_mi'); send(pg)
    assert sorted(sent[-1]['audio']) == THREE
    save_file(pg)                                                      # a backup after sending: it has the sent recordings
    assert pg.evaluate("()=>files.length") == 1 and sorted(pg.evaluate("()=>Object.keys(files[0].audio)")) == THREE
    assert pg.evaluate("()=>files[0].app") == 'nawiri-pamoja-contrib' and 'since' in pg.evaluate("()=>files[0]")
    save_file(pg)                                                      # right after: nothing newer than the last file
    assert pg.evaluate("()=>files.length") == 1 and pg.evaluate("()=>toasts[toasts.length-1]") == 'Nothing new since the last file'
    assert 'all sent' in new_count(pg)
    keep(pg, 'syl_mu'); save_file(pg)                                  # the next file: only what is newer than the last file
    assert pg.evaluate("()=>Object.keys(files[1].audio)") == ['syl_mu|luo']
    pg.evaluate("()=>exportAll(true)"); pg.wait_for_timeout(400)       # 📦 everything again
    assert len(pg.evaluate("()=>Object.keys(files[2].audio)")) == 4
    assert '(1 new)' in new_count(pg)
    assert pg.errors == [], pg.errors; c.close()

def test_not_sent_yet_then_file_instead(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma', 'syl_mo', 'syl_mi')
    fail['n'] = 1; pg.evaluate("()=>sendAll()")
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Not sent yet')", timeout=10000)
    pg.click('#modal >> text=💾 Save a backup file'); pg.wait_for_timeout(400)
    assert pg.evaluate("()=>files.length") == 1 and sent == []
    assert '(3 new)' in new_count(pg)
    send(pg); assert sorted(sent[-1]['audio']) == THREE                # the next send still sends everything
    assert pg.errors == [], pg.errors; c.close()

def test_review_answers_in_a_file_are_sent_later(browser, served):
    c, pg, sent, fail = start(browser, served)
    pg.evaluate("()=>{S.rev.ans.abc123abc123={a:'ok',at:stamp()};save()}")
    save_file(pg)
    assert [d['c'] for d in pg.evaluate("()=>files[0].decisions")] == ['abc123abc123']
    assert not pg.evaluate("()=>S.rev.sent.abc123abc123") and '(1 new)' in new_count(pg)
    send(pg); assert [d['c'] for d in sent[-1]['decisions']] == ['abc123abc123']
    assert pg.evaluate("()=>S.rev.sent.abc123abc123") == 1
    assert pg.errors == [], pg.errors; c.close()

def test_file_asks_for_the_agreement(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma'); pg.evaluate("()=>{S.helper.ok=false;save()}")
    pg.evaluate("()=>exportAll(false)"); pg.wait_for_timeout(200)
    assert 'One question first' in sheet(pg) and pg.evaluate("()=>files.length") == 0
    pg.click('#modal >> text=Yes, I agree'); pg.wait_for_timeout(400)
    assert pg.evaluate("()=>[S.helper.ok, files.length, !!$('modal')]") == [True, 1, False]
    assert pg.errors == [], pg.errors; c.close()

def block_end(pg):
    pg.evaluate("()=>{KIND.syl.forEach(i=>haveLocal.add(i.id+'|luo'));go('recorder',{lang:'luo',sc:'plan',blk:0})}"); pg.wait_for_timeout(300)
    return pg.inner_text('#app')

def test_block_end_shows_what_is_not_sent(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma', 'syl_mo', 'syl_mi')
    c.set_offline(True); t = block_end(pg)
    assert 'Block done – Erokamano!' in t
    assert '📤 3 not sent yet. They are safe on this phone – send when you have internet.' in t and '📤 Send now' not in t
    b = pg.locator('.pdone button', has_text='💾 Save a backup file'); assert b.count() == 1 and 'alt' in b.get_attribute('class')
    assert 'alt' not in pg.locator('.pgo').get_attribute('class')
    c.set_offline(False); t = block_end(pg)
    assert '📤 3 not sent yet' in t and 'backup' not in t
    b = pg.locator('.pdone button', has_text='📤 Send now'); assert b.count() == 1 and 'alt' not in b.get_attribute('class')
    assert 'alt' in pg.locator('.pgo').get_attribute('class')          # the next block is the second button
    b.click()
    pg.wait_for_function("()=>(($('modal')||{}).innerText||'').includes('Sent. Erokamano')", timeout=10000)
    pg.locator('#modal .sendb button').click(); pg.wait_for_timeout(300)
    t = pg.inner_text('#app'); assert '✓ Sent' in t and '📤 Send now' not in t and 'not sent yet' not in t
    assert 'alt' not in pg.locator('.pgo').get_attribute('class')
    assert sorted(sent[-1]['audio']) == THREE
    assert pg.errors == [], pg.errors; c.close()

def test_old_data_with_only_last_export(browser, served):
    c, pg, sent, fail = start(browser, served)
    T = pg.evaluate("""async ()=>{const T=Date.now()-864e5, o=JSON.parse(localStorage.np2); delete o.lastStamp; delete o.lastSend; delete o.lastFile;
      o.lastExport=T; o.notes=[{id:'',lang:'admin',text:'written before a file',ctx:'',at:T-500,by:'Mary'}]; localStorage.np2=JSON.stringify(o);
      await DB.put('syl_ma|luo',{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:T-1000,by:'Mary'}); return T}""")
    pg.reload(); pg.wait_for_timeout(600); pg.evaluate(HELPER); pg.evaluate(FILES)
    assert pg.evaluate("()=>[S.lastFile, S.lastSend]") == [T, None]
    assert '(2 new)' in new_count(pg)                                  # only saved in a file before: not sent yet
    save_file(pg); assert pg.evaluate("()=>[files.length, toasts[toasts.length-1]]") == [0, 'Nothing new since the last file']
    send(pg); d = sent[-1]
    assert list(d['audio']) == ['syl_ma|luo'] and [n['text'] for n in d['notes']] == ['written before a file']
    assert 'all sent' in new_count(pg)
    assert pg.errors == [], pg.errors; c.close()

def test_helpers_page_does_not_read_the_recordings_again(browser, served):
    c, pg, sent, fail = start(browser, served)
    keep(pg, 'syl_ma', 'syl_mo')
    pg.evaluate("()=>recScan()")
    pg.evaluate("()=>{window.GETS=0;const g=DB.get.bind(DB);DB.get=k=>{GETS++;return g(k)}}")
    assert '(2 new)' in new_count(pg) and pg.evaluate("()=>GETS") == 0
    keep(pg, 'syl_mi'); assert '(3 new)' in new_count(pg) and pg.evaluate("()=>GETS") == 0   # keepRec keeps RECS current
    pg.evaluate("()=>delAudio('syl_mi','luo')"); pg.wait_for_timeout(200)
    assert '(2 new)' in new_count(pg) and pg.evaluate("()=>GETS") == 0
    assert pg.errors == [], pg.errors; c.close()
