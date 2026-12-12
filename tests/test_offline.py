"""#150: the service worker installs only the page; pictures and voices are filled step by step while the page is open
   and online, resumable, never downloaded twice; the old media cache stays until the new one is complete (nearly full
   device); the main menu shows how ready the device is offline (⏳ N % · ✓ 📴 · ⚠)."""
import collections, http.server, io, json, math, re, struct, threading, wave, pytest
from conftest import ROOT, copy_repo, open_page
from test_contributions import deploy

MEDIA = re.compile(r'^/(audio/(luo|en)|pics/(noto|own))/')


class Srv:
    """A local web server like GitHub Pages, but with `Cache-Control: no-store` (so offline only the service worker can
    open the page) and a switch for pictures and recordings: 'ok', 'drop' (the connection dies), 'stall' (never answers).
    `allow` = how many more media files are served before it switches to 'drop'. `got` counts each media file served."""
    def __init__(self, root):
        srv = self; self.mode = 'ok'; self.allow = None; self.got = collections.Counter(); self.release = threading.Event()
        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(s, *a, **k): super().__init__(*a, directory=str(root), **k)
            def log_message(s, *a): pass
            def end_headers(s): s.send_header('Cache-Control', 'no-store'); super().end_headers()
            def do_GET(s):
                if MEDIA.match(s.path):
                    if srv.allow is not None:
                        if srv.allow <= 0: srv.mode = 'drop'
                        srv.allow -= 1
                    if srv.mode == 'stall': srv.release.wait(150)
                    if srv.mode != 'ok': s.close_connection = True; return
                    srv.got[s.path] += 1
                super().do_GET()
        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.origin = 'http://127.0.0.1:%d' % self.httpd.server_address[1]; self.url = self.origin + '/index.html'
    def media(self, kind): return sum(n for p, n in self.got.items() if p.startswith('/' + kind + '/'))
    def close(self): self.release.set(); self.httpd.shutdown(); self.httpd.server_close()

SIGN = "()=>$('offs')?$('offs').textContent.replace(/\u00a0/g,' ').trim():null"
READY = "()=>offReady()"


@pytest.fixture
def srv(app_url):
    s = Srv(ROOT); yield s; s.close()


def test_install_does_not_wait_for_media(browser, srv):
    srv.mode = 'stall'                                   # pictures and recordings never answer
    c, pg = open_page(browser, srv.url)
    pg.wait_for_function("()=>!!navigator.serviceWorker.controller", timeout=8000)      # active and in control within seconds
    pg.wait_for_function("()=>OFF.k", timeout=8000)
    assert pg.evaluate(SIGN) == '⏳ 0 %' and not pg.evaluate(READY)
    c.set_offline(True); pg.reload(); pg.wait_for_timeout(800)                         # no-store: only the service worker can open it
    assert pg.evaluate("()=>PATH.length>200 && !!$('app').innerHTML && !!navigator.serviceWorker.controller")
    pg.wait_for_function("()=>/📶/.test($('offs').textContent)", timeout=8000)
    assert pg.evaluate(SIGN) == '⏳ 0 % · 📶'
    assert pg.errors == [], pg.errors
    c.set_offline(False); c.close()


def test_filling_resumes_where_it_stopped(browser, srv):
    pics = json.loads((ROOT / 'pics/manifest.json').read_text())
    srv.allow = 60                                       # the connection dies after 60 pictures
    c, pg = open_page(browser, srv.url)
    pg.wait_for_function("()=>OFF.k && !OFF.busy && OFF.done>0", timeout=30000)
    first = pg.evaluate("()=>OFF.done"); assert 0 < first < len(pics)
    c.set_offline(True); pg.reload()                    # airplane mode: the sign says how far it got and that it needs internet
    pg.wait_for_function("()=>OFF.k && /📶/.test($('offs').textContent)", timeout=10000)
    n = int(re.match(r'⏳ (\d+) % · 📶$', pg.evaluate(SIGN)).group(1)); assert n < 100
    pg.set_viewport_size({'width': 320, 'height': 640})                                # the main menu still fits 320 px
    assert pg.evaluate("()=>document.documentElement.scrollWidth<=320 && $('offs').getBoundingClientRect().right<=320")
    srv.allow = None; srv.mode = 'ok'; c.set_offline(False)                           # internet again: no second deploy needed
    pg.wait_for_function(READY, timeout=90000)
    assert pg.evaluate(SIGN) == '✓ 📴'
    assert pg.evaluate("()=>$('offs').querySelector('[aria-label]').getAttribute('aria-label')") == 'Ready offline'
    assert srv.media('pics') == len(pics) and max(srv.got.values()) == 1               # every picture fetched once
    c.set_offline(True); pg.reload(); pg.wait_for_function("()=>OFF.k", timeout=10000)
    assert pg.evaluate(SIGN) == '✓ 📴'                                                  # still ready offline
    assert pg.errors == [], pg.errors
    c.set_offline(False); c.close()


def test_the_sign_is_hidden_from_a_file(page):
    assert page.evaluate("()=>[!!$('offs'), offH(), offLine()]") == [False, '', '']
    page.set_viewport_size({'width': 320, 'height': 640})
    assert page.evaluate("()=>document.documentElement.scrollWidth") <= 320


def wav(path, hz):
    """a short real clip (0.3 s tone), so the app can play it"""
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
    w.writeframes(b''.join(struct.pack('<h', int(8000 * math.sin(2 * math.pi * hz * i / 8000))) for i in range(2400))); w.close()
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b.getvalue())

IDS = ['syl_ma', 'syl_mi', 'syl_mo', 'ani_dog', 'ani_cat', 'ani_cow', 'ani_goat', 'ani_hen']


def test_update_on_a_nearly_full_device_keeps_the_old_media(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo')
    for k, id_ in enumerate(IDS): wav(root / 'contributions/audio/luo' / (id_ + '.wav'), 300 + 40 * k)
    deploy(root, 'a')
    s = Srv(root)
    try:
        c, pg = open_page(browser, s.url)
        pg.wait_for_function(READY, timeout=90000)
        assert pg.evaluate("()=>[OFF.voices, OFF.pics[0]===OFF.pics[1]]") == [[len(IDS), len(IDS)], True]
        assert pg.evaluate("()=>{go('helper',{more:1});return $('offst').textContent}").startswith('Ready offline: page ✓ · pictures ')   # under “More ⋯” (#312)
        pg.evaluate("()=>go('who')")
        old = pg.evaluate("async()=>(await caches.keys()).filter(k=>/^np-audio-/.test(k))"); assert len(old) == 1
        olds = pg.evaluate("async(n)=>(await (await caches.open(n)).keys()).map(r=>r.url)", old[0])

        # nearly full: room for the new page, not for a second copy of the pictures and voices
        media = sum(f.stat().st_size for f in list((root / 'pics').rglob('*.svg')) + list((root / 'audio').rglob('*.wav')))
        shell = sum((root / f).stat().st_size for f in ['index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png'])
        usage = pg.evaluate("async()=>(await navigator.storage.estimate()).usage")
        cdp = c.new_cdp_session(pg)
        cdp.send('Storage.overrideQuotaForOrigin', {'origin': s.origin, 'quotaSize': usage + shell * 2 + media // 3})

        wav(root / 'contributions/audio/luo/ani_cat.wav', 900); deploy(root, 'b')      # one changed recording
        s.got.clear(); pg.reload()
        pg.wait_for_function("()=>OFF.full", timeout=60000)
        assert pg.evaluate(SIGN).startswith('⚠ ') and not pg.evaluate(READY)
        assert '⚠ Storage full: make space on this device' in pg.evaluate("()=>{go('helper');return $('offwarn').textContent}")   # on the main part (#312)
        pg.evaluate("()=>go('who')")
        keys = pg.evaluate("async()=>(await caches.keys()).filter(k=>/^np-audio-/.test(k))")
        assert old[0] in keys and len(keys) == 2                                        # the old media cache is still there
        assert set(olds) <= set(pg.evaluate("async(n)=>(await (await caches.open(n)).keys()).map(r=>r.url)", old[0]))   # nothing deleted from it

        c.set_offline(True); pg.reload(); pg.wait_for_timeout(800)                     # offline: every old picture and voice is there
        bad = pg.evaluate("""async(us)=>{const bad=[];for(const u of us){try{const r=await fetch(u);if(!r.ok)bad.push(u)}catch(e){bad.push(u)}}return bad}""", olds)
        assert bad == [] and pg.evaluate("async()=>await playAudio('syl_ma','luo')")
        c.set_offline(False)

        cdp.send('Storage.overrideQuotaForOrigin', {'origin': s.origin})              # space again
        pg.evaluate("()=>offFill()")
        pg.wait_for_function(READY, timeout=90000)
        assert pg.evaluate("async()=>(await caches.keys()).filter(k=>/^np-audio-/.test(k))") == [k for k in keys if k != old[0]]   # only now deleted
        # unchanged files were copied from the old cache, not downloaded: only the changed recording came from the server
        assert dict(s.got) == {p: 1 for p in s.got if p.startswith('/audio/luo/ani_cat.wav')} and s.media('audio') == 1 and s.media('pics') == 0
        assert pg.evaluate("async()=>await playAudio('ani_cat','luo')")
        assert pg.errors == [], pg.errors
        c.close()
    finally:
        s.close()
