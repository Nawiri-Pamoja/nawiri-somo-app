""""Send" from the app → the real Worker (worker/somo-inbox.js, GitHub simulated) → review by super-helpers → live.
   Normal helpers never reach children directly; the Dholuo and the English super-helper each decide their language."""
import glob, hashlib, json, os, subprocess, time
from conftest import copy_repo, open_page
from test_contributions import Server, deploy

KEYS = {'luo': 'luo-super-key-0123456789abcdef', 'en': 'en-super-key-0123456789abcdef'}
WIFI = "Object.defineProperty(navigator,'connection',{get:()=>({type:'wifi'})})"
CELL = "Object.defineProperty(navigator,'connection',{get:()=>({type:'cellular'})})"

def worker(root, origin):
    sk = {hashlib.sha256(KEYS['luo'].encode()).hexdigest(): {'name': 'Achieng', 'langs': ['luo']},
          hashlib.sha256(KEYS['en'].encode()).hexdigest(): {'name': 'Philipp', 'langs': ['en']}}
    p = subprocess.Popen(['node', str(root / 'worker' / 'dev_server.mjs'), str(root), origin, json.dumps(sk)], stdout=subprocess.PIPE, text=True)
    port = int(p.stdout.readline().split()[1])
    return p, 'http://127.0.0.1:%d' % port

def build_with(root, url, tag):
    os.environ['SOMO_SEND_URL'] = url
    try: deploy(root, tag)
    finally: del os.environ['SOMO_SEND_URL']

def sheet_text(pg): return pg.evaluate("()=>($('modal')||{}).innerText||''")

def wait_sent(pg):
    for _ in range(60):
        t = sheet_text(pg)
        if 'Sent.' in t or 'Not sent' in t: return t
        pg.wait_for_timeout(250)
    return sheet_text(pg)

def record(pg, sid, lg):
    pg.evaluate("([id,lg])=>startRec(id,lg)", [sid, lg]); pg.wait_for_timeout(900)
    pg.evaluate("()=>stopRec()"); pg.wait_for_timeout(500); pg.evaluate("()=>keepRec()"); pg.wait_for_timeout(300)

def shot(pg, name):
    if os.environ.get('NP_SHOTS'): pg.screenshot(path=os.path.join(os.environ['NP_SHOTS'], name + '.png'))

def set_pin(pg, pin='2580'):
    assert pg.evaluate("()=>view") == 'pin' and 'Choose a PIN' in pg.inner_text('#app')
    pg.fill('#pin', pin); pg.wait_for_timeout(100); assert 'once more' in pg.inner_text('#app')
    pg.fill('#pin', pin); pg.wait_for_timeout(300)

def inbox(root): return sorted(glob.glob(str(root / 'contributions' / 'inbox' / '**' / '*.json'), recursive=True))

def test_send_review_and_publish(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo'); srv = Server(root); origin = srv.url.rsplit('/', 1)[0]
    wp, wurl = worker(root, origin)
    try:
        build_with(root, wurl, 'a')
        # 1. a normal helper on mobile data
        c, pg = open_page(browser, srv.url); c.add_init_script(CELL); pg.reload(); pg.wait_for_timeout(800)
        pg.evaluate("()=>{helper=true;S.helper.name='Mary Akinyi';S.helper.ok=true;go('helper')}")
        pg.evaluate("()=>{openEdit('ani_ant');$('eluo').value='kich mathindo';$('enote').value='small black ant';saveEdit()}")
        pg.evaluate("()=>{S.added.push({en:'mango juice',luo:'pi maembe',pic:'🥭',at:Date.now(),by:'Mary Akinyi'});save()}")
        record(pg, 'syl_ma', 'luo'); record(pg, 'abc_a', 'en')
        pg.evaluate("()=>go('helper')"); pg.wait_for_timeout(600)
        assert '4 new' in pg.inner_text('#sendn'); shot(pg, '1-helper-send')
        c.set_offline(True); pg.evaluate("()=>sendAll()"); pg.wait_for_timeout(300)
        assert 'No internet' in sheet_text(pg); pg.evaluate("()=>closeModal()"); c.set_offline(False)
        pg.evaluate("()=>sendAll()"); pg.wait_for_timeout(1500)
        t = sheet_text(pg); assert 'Mobile data' in t and 'KB' in t and '2 recordings' in t and '1 correction ·' in t; shot(pg, '2-mobile-data')
        pg.click('text=📤 Send now'); t = wait_sent(pg); assert 'Sent.' in t and 'super-helper checks' in t, t
        f = inbox(root); assert len(f) == 1
        d = json.load(open(f[0])); assert 'role' not in d and d['by'] == 'Mary Akinyi' and d['edits']['ani_ant']['luo'] == 'kich mathindo'
        pg.evaluate("()=>{closeModal();go('helper')}"); pg.wait_for_timeout(500); assert 'all sent' in pg.inner_text('#sendn')
        assert pg.errors == [], pg.errors; c.close()
        # a second helper also records the English letter: the English super-helper will compare A and B
        c, pg = open_page(browser, srv.url); c.add_init_script(WIFI); pg.reload(); pg.wait_for_timeout(800)
        pg.evaluate("()=>{helper=true;S.helper.name='Otieno';S.helper.ok=true}"); record(pg, 'abc_a', 'en')
        pg.evaluate("()=>sendAll()"); assert 'Sent.' in wait_sent(pg); c.close()

        build_with(root, wurl, 'b')
        q = json.load(open(root / 'review' / 'queue.json'))['items']
        assert {i['q'] for i in q} == {'edit:ani_ant', 'word:mango juice', 'audio:syl_ma|luo', 'audio:abc_a|en'}
        assert 'kich mathindo' not in (root / 'src' / 'data_community.js').read_text()

        # 2. the Dholuo super-helper opens her link once; her app shows what waits for her language only
        c, pg = open_page(browser, srv.url + '#superkey=' + KEYS['luo']); c.add_init_script(WIFI)
        pg.wait_for_timeout(1000); assert pg.evaluate("()=>!S.sup") ; shot(pg, '6-choose-pin')       # not saved before a PIN is chosen
        set_pin(pg); pg.wait_for_timeout(1500)
        assert pg.evaluate("()=>[S.sup.name, S.sup.langs, location.hash, view, helper]") == ['Achieng', ['luo'], '', 'helper', True]
        # children use her device too: the helper area now needs the PIN, not the sum
        pg.evaluate("()=>{helper=false;go('who')}"); pg.evaluate("()=>helperGate()"); pg.wait_for_timeout(200)
        assert pg.evaluate("()=>view") == 'pin' and 'Super-helper PIN' in pg.inner_text('#app')
        pg.fill('#pin', '1111'); pg.wait_for_timeout(200); assert pg.evaluate("()=>[view, helper]") == ['pin', False]
        pg.fill('#pin', '2580'); pg.wait_for_timeout(200); assert pg.evaluate("()=>[view, helper]") == ['helper', True]
        pg.evaluate("()=>{helperTouch=Date.now()-11*60000;helperIdle()}"); assert pg.evaluate("()=>[view, helper]") == ['who', False]   # left lying around
        pg.evaluate("()=>{helperGate()}"); pg.fill('#pin', '2580'); pg.wait_for_timeout(200)
        pg.evaluate("()=>go('who')"); pg.wait_for_timeout(300); assert pg.inner_text('#hstat .gbadge') == '' and not any(ch.isdigit() for ch in pg.inner_text('#hstat')); shot(pg, '0-start-bell')
        assert pg.evaluate("()=>helper") is False                                  # back on the start screen: helper mode is closed
        pg.evaluate("()=>go('rev',{})"); pg.wait_for_timeout(300); shot(pg, '3-review-text')
        assert 'kich mathindo' in pg.inner_text('#app') and 'small black ant' in pg.inner_text('#app')
        pg.click('text=✓ Right'); pg.wait_for_timeout(200)                                  # the correction: right
        assert 'pi maembe' in pg.inner_text('#app'); pg.click('text=✗ Wrong'); pg.wait_for_timeout(200)   # the new word: wrong
        assert 'Is this recording' in pg.inner_text('#app'); pg.click('text=✓ Good'); pg.wait_for_timeout(200)
        assert 'All checked' in pg.inner_text('#app')
        pg.evaluate("()=>confirmIt('ani_cat')")           # and her own check: “this Dholuo is right”
        pg.evaluate("()=>sendAll()"); pg.wait_for_timeout(300); assert 'Do you agree' in sheet_text(pg)   # asked once, explicitly
        assert pg.input_value('#aname') == 'Achieng'; pg.click('text=☑ Yes, I agree – send'); pg.wait_for_timeout(200)
        assert 'Super-helper PIN' in sheet_text(pg); n0 = len(inbox(root))           # what she sends goes live: the PIN right before
        pg.fill('#sendpin', '1111'); pg.wait_for_timeout(500); assert 'Super-helper PIN' in sheet_text(pg) and len(inbox(root)) == n0
        pg.fill('#sendpin', '2580'); t = wait_sent(pg); assert 'Sent.' in t and 'Dholuo work goes into the app' in t, t
        assert pg.errors == [], pg.errors; c.close()

        # 3. the English super-helper types his key in the helper area (under “More ⋯” since #312) and checks the English recording
        c, pg = open_page(browser, srv.url); c.add_init_script(WIFI); pg.reload(); pg.wait_for_timeout(800)
        pg.evaluate("()=>{helper=true;S.helper.ok=true;go('helper',{more:1})}"); pg.fill('#skey', KEYS['en']); pg.click('text=OK'); pg.wait_for_timeout(800)
        set_pin(pg, '0471'); pg.wait_for_timeout(1500)
        assert '🔔 1 to check' in pg.inner_text('#app')
        pg.evaluate("()=>go('rev',{})"); pg.wait_for_timeout(500); shot(pg, '4-review-audio-ab')
        assert 'Several recordings' in pg.inner_text('#app'); pg.click('.ropt >> nth=1 >> text=✓ This one'); pg.wait_for_timeout(200)
        assert 'All checked' in pg.inner_text('#app'); shot(pg, '5-review-done')
        pg.evaluate("()=>sendAll()"); pg.wait_for_timeout(200); pg.fill('#sendpin', '0471'); t = wait_sent(pg); assert 'Sent.' in t, t
        assert pg.errors == [], pg.errors; c.close()

        roles = [json.load(open(x)).get('role') for x in inbox(root)]
        assert {'name': 'Achieng', 'langs': ['luo']} in roles and {'name': 'Philipp', 'langs': ['en']} in roles

        # 4. after the next build: only what a super-helper approved (or did) is live
        build_with(root, wurl, 'c')
        assert json.load(open(root / 'review' / 'queue.json'))['items'] == []
        js = (root / 'src' / 'data_community.js').read_text()
        assert 'kich mathindo' in js and '"paka"' in js and 'pi maembe' not in js
        man = json.load(open(root / 'audio' / 'manifest.json')); assert 'syl_ma' in man['luo'] and 'abc_a' in man['en']
        c, pg = open_page(browser, srv.url); pg.wait_for_timeout(1500)
        assert pg.evaluate("()=>[luoOf(I('ani_ant')), luoOf(I('ani_cat')), !!I('own_mango-juice'), COMMUNITY.by.includes('Achieng')]") == ['kich mathindo', 'paka', False, True]
        assert pg.errors == [], pg.errors; c.close()
    finally:
        wp.kill(); srv.httpd.shutdown()
