"""From helpers' devices to the published app: export → merge → build → a fresh device gets corrections, words, voices and works offline.
   Uses a throw-away copy of the repo and a local web server (needed for the service worker)."""
import base64, glob, hashlib, http.server, json, os, re, threading, time, functools, pytest
from conftest import copy_repo, build, open_page

def device(browser, url, name, fixes, tag, tmp):
    c, pg = open_page(browser, url)
    pg.evaluate("([n])=>{helper=true;S.helper.name=n;S.helper.ok=true;go('helper',{more:1})}", [name])   # “📥 Import” is under “More ⋯” (#312)
    for id_, v in fixes:
        if v is None: pg.evaluate("(id)=>confirmIt(id)", id_)
        else: pg.evaluate("([id,v])=>{openEdit(id);$('eluo').value=v;$('enote').value='note from '+S.helper.name;saveEdit()}", [id_, v])
        pg.wait_for_timeout(30)
    pg.evaluate("([t])=>{S.added.push({en:'cassava bread '+t,luo:'kuon marieba',pic:'🫓',at:Date.now(),by:S.helper.name});save()}", [tag])
    for sid, lg in [('syl_ma', 'luo'), ('bod_ear', 'luo'), ('abc_a', 'en'), ('pat_this_ani_dog', 'en')]:
        pg.evaluate("([id,lg])=>startRec(id,lg)", [sid, lg]); pg.wait_for_timeout(900)
        pg.evaluate("()=>stopRec()"); pg.wait_for_timeout(500); pg.evaluate("()=>keepRec()"); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.evaluate("()=>exportAll(false)")
    path = os.path.join(tmp, dl.value.suggested_filename); dl.value.save_as(path)
    assert pg.errors == [], pg.errors
    return c, pg, path

class Server:
    """A small local web server (the service worker needs http) that remembers which files were downloaded."""
    def __init__(self, root):
        log = self.log = []
        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(s, *a, **k): super().__init__(*a, directory=str(root), **k)
            def log_message(s, fmt, *args): log.append(fmt % args)
        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = 'http://127.0.0.1:%d/index.html' % self.httpd.server_address[1]
    def audio_gets(self): return [l for l in self.log if 'GET /audio/' in l and 'manifest' not in l]

def deploy(root, tag):
    """What .github/workflows/deploy.yml does: build, then set the cache versions in sw.js."""
    build(root)
    h = hashlib.sha1(b''.join(open(f, 'rb').read() for f in sorted(glob.glob(str(root / 'audio/**/*'), recursive=True)) if os.path.isfile(f))).hexdigest()[:8]
    s = (root / 'sw.js').read_text()
    s = re.sub(r"^const VERSION = '[^']*';", "const VERSION = 'np-%s';" % tag, s, flags=re.M)
    s = re.sub(r"^const AUDIO = '[^']*';", "const AUDIO = 'np-audio-%s';" % h, s, flags=re.M)
    (root / 'sw.js').write_text(s)

def test_helpers_work_reaches_every_device_and_works_offline(browser, tmp_path):
    root = copy_repo(tmp_path / 'repo'); build(root); url = (root / 'index.html').as_uri()
    cA, pA, fA = device(browser, url, 'Mary Akinyi', [('bod_ear', None), ('ani_cat', 'paka'), ('ani_ant', 'ochungulo')], 'A', tmp_path)
    time.sleep(0.05)
    cB, pB, fB = device(browser, url, 'Otieno Ouma', [('ani_ant', 'kich mathindo')], 'B', tmp_path)
    pB.set_input_files('input[type=file]', fA); pB.wait_for_timeout(800)       # a lead device collects
    assert pB.evaluate("()=>[S.edits.ani_ant.by, S.added.length]") == ['Otieno Ouma', 2]
    for c in (cA, cB): c.close()

    (root / 'contributions' / 'visit').mkdir(parents=True)
    for f in (fA, fB): (root / 'contributions' / 'visit' / os.path.basename(f)).write_bytes(open(f, 'rb').read())
    deploy(root, 'a')
    report = (root / 'review' / 'community-report.md').read_text()
    assert 'Mary Akinyi' in report and 'Otieno Ouma' in report and 'ani_ant' in report      # the disagreement is reported

    srv = Server(root)
    c, pg = open_page(browser, srv.url)
    pg.wait_for_timeout(3000); pg.reload(); pg.wait_for_timeout(1500)
    r = pg.evaluate("""async()=>({ant:luoOf(I('ani_ant')), st:statusOf(I('ani_ant')), word:!!I('own_cassava-bread-a'), by:COMMUNITY.by,
      voice:hasAudio('syl_ma','luo')&&hasAudio('abc_a','en'), plays:await playAudio('abc_a','en')})""")
    assert r == {'ant': 'kich mathindo', 'st': 'corrected', 'word': True, 'by': r['by'], 'voice': True, 'plays': True} and len(r['by']) == 2
    first = len(srv.audio_gets()); assert first >= 4

    c.set_offline(True); pg.reload(); pg.wait_for_timeout(1500)                 # airplane mode
    assert pg.evaluate("async()=>PATH.length>200 && await playAudio('syl_ma','luo')")
    c.set_offline(False)

    # an update with one changed recording: only that one file is downloaded again
    d = json.load(open(fA)); k = 'abc_a|en'; v = dict(d['audio'][k]); v['ts'] = int(time.time() * 1000)
    v['data'] = d['audio']['syl_ma|luo']['data']
    json.dump({'app': 'nawiri-pamoja-contrib', 'v': 1, 'at': '2030-01-01T00:00:00Z', 'by': 'Mary Akinyi', 'edits': {}, 'added': [], 'audio': {k: v}},
              open(root / 'contributions' / 'visit' / 'update.txt', 'w'))
    deploy(root, 'b')
    before = len(srv.audio_gets()); pg.reload(); pg.wait_for_timeout(3000); pg.reload(); pg.wait_for_timeout(2000)
    assert len(srv.audio_gets()) - before == 1
    assert pg.errors == [], pg.errors
    c.close(); srv.httpd.shutdown()
