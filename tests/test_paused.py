"""The pause switch (tools/pause_site.sh, the file PAUSED): the site and every device that comes online show “Somo is
   paused”; what Somo keeps on the device stays, and after the pause the app is back with it, media not downloaded twice."""
import re, shutil, subprocess
from conftest import ROOT, open_page
from test_offline import Srv

def site(dst, tag, paused=False):
    """As deploy.yml assembles it: the app's files, the versions in sw.js, then the pause if asked for."""
    if dst.exists(): shutil.rmtree(dst)
    dst.mkdir()
    for f in ('index.html', 'sw.js', 'manifest.webmanifest'): shutil.copy(ROOT / f, dst / f)
    for d in ('icons', 'audio', 'pics'): shutil.copytree(ROOT / d, dst / d)
    (dst / 'review').mkdir(); (dst / 'review/queue.json').write_text('{}')
    s = (dst / 'sw.js').read_text()
    s = re.sub(r"^const VERSION = '[^']*';", "const VERSION = 'np-%s';" % tag, s, flags=re.M)
    s = re.sub(r"^const AUDIO = '[^']*';", "const AUDIO = 'np-audio-same';", s, flags=re.M)
    (dst / 'sw.js').write_text(s)
    if paused: subprocess.run(['bash', str(ROOT / 'tools/pause_site.sh'), str(dst)], check=True, capture_output=True)

STORED = "async()=>[JSON.parse(localStorage.getItem('np2')).notes.map(n=>n.text), (await (await caches.open('np-audio-same')).keys()).length]"

def shows(pg, url, paused):
    """The device opens Somo until it shows the wanted page: at most three times (the first may still show the kept copy)."""
    for i in range(3):
        pg.goto(url); pg.wait_for_timeout(2500)
        if (pg.title() == 'Somo is paused') == paused: return i + 1
    raise AssertionError(pg.title())

def test_a_device_with_somo_is_paused_and_comes_back(browser, app_url, tmp_path):
    dst = tmp_path / 'site'; site(dst, 'a'); srv = Srv(dst)
    c, pg = open_page(browser, srv.url)
    pg.wait_for_function("()=>!!navigator.serviceWorker.controller&&offReady()", timeout=60000)
    pg.evaluate("()=>{S.notes=[{at:stamp(),text:'not sent yet',lang:'en',id:''}];save()}")
    before = pg.evaluate(STORED); assert before[0] == ['not sent yet'] and before[1] > 100
    site(dst, 'b', paused=True)
    assert shows(pg, srv.url, True) <= 2                        # the second opening at the latest
    assert 'still on this device' in pg.inner_text('body') and pg.evaluate(STORED) == before
    c.set_offline(True); pg.reload(); pg.wait_for_timeout(500)
    assert pg.title() == 'Somo is paused'                      # also offline: the kept copy of the app is gone
    c.set_offline(False)
    got = srv.media('audio') + srv.media('pics'); site(dst, 'c')
    assert shows(pg, srv.url, False) <= 2
    pg.wait_for_function("()=>offReady()", timeout=60000)
    assert pg.evaluate("()=>S.notes.map(n=>n.text)") == ['not sent yet'] and pg.evaluate(STORED) == before
    assert srv.media('audio') + srv.media('pics') == got       # nothing downloaded twice
    c.close(); srv.close()

def test_the_paused_site_holds_nothing_but_the_page(tmp_path):
    dst = tmp_path / 'site'; (ROOT / 'index.html').exists() or __import__('conftest').build(ROOT)
    site(dst, 'p', paused=True)
    files = sorted(str(p.relative_to(dst)) for p in dst.rglob('*') if p.is_file() and not str(p.relative_to(dst)).startswith('icons/'))
    assert files == ['audio/manifest.json', 'index.html', 'manifest.webmanifest', 'sw.js']
    page = (dst / 'index.html').read_text(); assert '<script' not in page and 'http' not in page
    shell = re.search(r'const SHELL = \[(.*?)\]', (dst / 'sw.js').read_text()).group(1)      # else sw.js does not install
    for f in re.findall(r"'([^']+)'", shell): assert f == './' or (dst / f).exists(), f

def test_the_deploy_asks_for_the_switch_last():
    w = (ROOT / '.github/workflows/deploy.yml').read_text()
    step = 'if [ -f PAUSED ]; then bash tools/pause_site.sh _site; fi'
    assert w.index('AUDIO_VER=') < w.index(step) < w.index('upload-pages-artifact')
