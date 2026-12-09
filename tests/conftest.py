"""Shared setup for the Somo tests.
   Run:  pip install pytest playwright fonttools && playwright install chromium && pytest -q tests
   Optional: CHROME=/path/to/chrome to use an installed browser instead of Playwright's Chromium."""
import os, pathlib, shutil, subprocess, sys, pytest
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = pathlib.Path(__file__).parent / 'js'

# what a control shows (#58): its text, with every icon (`icon()` shows a file of design/icons/ui/ instead of the emoji)
# replaced by the emoji it stands for, which is the icon's aria-label. So the tests name ↻ ▶ ✕ whether or not there is a
# file. A JS function for page.evaluate / locator.evaluate (first used in test_result_screen.py, PR #273; #275 ▶).
SIGN = "e=>{const c=e.cloneNode(true);c.querySelectorAll('.ico').forEach(i=>i.replaceWith(i.getAttribute('aria-label')));return c.textContent.trim()}"

def build(root):
    subprocess.run([sys.executable, 'build.py'], cwd=root, check=True, capture_output=True, env={**os.environ, 'NP_NO_POLISH': '1'})

def copy_repo(dst):
    """A throw-away copy of the repo (for tests that add contributions and rebuild)."""
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns('.git', '.cache', '__pycache__', 'index.html', 'MD'))
    for f in list((pathlib.Path(dst) / 'contributions').glob('**/*.txt')) + list((pathlib.Path(dst) / 'contributions').glob('**/*.json')): f.unlink()
    return pathlib.Path(dst)

@pytest.fixture(scope='session')
def app_url():
    build(ROOT)
    return (ROOT / 'index.html').as_uri()

@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as p:
        kw = {'args': ['--no-sandbox', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']}
        if os.environ.get('CHROME'): kw['executable_path'] = os.environ['CHROME']
        try: b = p.chromium.launch(**kw)
        except Exception:                        # Playwright's own browser not downloaded: use an installed Chrome
            ch = 'executable_path' not in kw and (shutil.which('google-chrome') or shutil.which('chromium'))
            if not ch: raise
            b = p.chromium.launch(executable_path=ch, **kw)
        yield b
        b.close()

def open_page(browser, url, **ctx):
    c = browser.new_context(**{'viewport': {'width': 412, 'height': 860}, 'accept_downloads': True, **ctx})
    # headless Chrome has no voices; a real device needs an English one for stage A, so the tests pretend to have one
    c.add_init_script("try{speechSynthesis.getVoices=()=>[{name:'Test English',lang:'en-GB'}]}catch(e){}")
    pg = c.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(url); pg.wait_for_timeout(500)
    return c, pg

@pytest.fixture
def page(browser, app_url):
    c, pg = open_page(browser, app_url)
    yield pg
    assert pg.errors == [], pg.errors
    c.close()
