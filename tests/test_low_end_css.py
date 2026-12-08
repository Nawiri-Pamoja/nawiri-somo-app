"""#155: the CSS on older Chrome and the endless pulses.
Below Chrome 87 `inset` is unknown, below 79 `clamp()`/`min()`/`max()`: an old browser drops such a declaration. So every
`font-size:clamp(…)` has a plain px size before it, and `.modal` has top/right/bottom/left. The pulse of the next lesson on
the path and of ↻ / ▶ runs 6 times and then stands still (box-shadow repaints 60 times a second); with
`prefers-reduced-motion` it does not run at all."""
import re
from conftest import ROOT, open_page
from test_instructions import KID
from test_result_screen import FIN, STATES

CSS = (ROOT / 'src' / 'app.css').read_text(encoding='utf-8')

# what an old Chrome does: a declaration with an unknown function or property is dropped, the one before it stays.
# Done in the page's style text (the CSSOM keeps only the last value of a property, so the px size before is not there)
OLD = r"""()=>{ for (const s of document.querySelectorAll('style'))
  s.textContent = s.textContent.replace(/\b(clamp|min|max)\(/g, 'x-$1(').replace(/([;{])inset:/g, '$1x-inset:'); }"""
FIRST = "()=>{ ctx = {av: '🦁'}; mkP('en', 'A'); startSession(PATH[0], [Object.assign({}, firstSound('m', 1)[0], {l: 'm'})]); }"
BIG = "()=>parseFloat(getComputedStyle(document.querySelector('#exb .prompt .hand.xl')).fontSize)"
MODAL = "()=>{ const r = document.getElementById('modal').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, innerHeight]; }"
SHEET = "()=>{ sheet('<p>Test</p>', [['OK', 'closeModal()']]); }"
# running animations by name (a finished one without fill is no longer in getAnimations())
ANIMS = "()=>document.getAnimations().filter(a => a.playState === 'running').map(a => [a.animationName, a.effect.getComputedTiming().iterations])"


def test_every_clamp_font_size_has_a_px_size_before_it():
    n = CSS.count('font-size:clamp(')
    assert n >= 13
    assert len(re.findall(r'font-size:\d+px;font-size:clamp\(', CSS)) == n
    modal = re.search(r'\.modal\{([^}]*)\}', CSS)[1].split(';')
    assert all(d in modal for d in ('position:fixed', 'top:0', 'right:0', 'bottom:0', 'left:0')), modal


def test_old_chrome_keeps_big_letters_and_sheets(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 360, 'height': 740})
    try:
        page.evaluate(FIRST); page.wait_for_timeout(100)
        assert page.evaluate(BIG) == 96                                  # current Chrome: clamp() as before, not the fallback
        page.evaluate(SHEET); now = page.evaluate(MODAL); page.evaluate("()=>closeModal()")
        assert now[:2] == [0, 0] and now[3] == now[4] and now[2] > 300, now   # the dimmed backdrop covers the window
        page.evaluate(OLD); page.wait_for_timeout(100)
        assert page.evaluate(BIG) > 60                                   # was the inherited size (18 px) without the fallback
        page.evaluate(SHEET)
        assert page.evaluate("()=>getComputedStyle(document.getElementById('modal')).position") == 'fixed'
        assert page.evaluate(MODAL) == now                               # without `inset`: the same as in current Chrome
        assert page.errors == [], page.errors
    finally:
        c.close()


def test_pulses_stop_after_six_runs(page):
    page.evaluate(KID, 'en'); page.evaluate("()=>go('home')"); page.wait_for_timeout(200)
    assert page.locator('.node.now .ne').count() == 1
    assert ['pulse', 6] in page.evaluate(ANIMS)
    page.wait_for_timeout(10000)
    assert page.locator('.node.now .ne').count() == 1 and page.evaluate(ANIMS) == []
    # ↻ on the result screen of a lesson not passed yet still pulses, 6 times
    page.evaluate(FIN, STATES['again']); page.wait_for_timeout(200)
    assert page.locator('#app .row2 .go.pulse').count() == 1
    assert ['gopulse', 6] in page.evaluate(ANIMS)
    page.wait_for_timeout(6500)
    assert page.evaluate(ANIMS) == []


def test_no_pulse_with_reduced_motion(browser, app_url):
    c, page = open_page(browser, app_url, reduced_motion='reduce')
    try:
        page.evaluate(KID, 'en'); page.evaluate("()=>go('home')"); page.wait_for_timeout(300)
        assert page.locator('.node.now .ne').count() == 1 and page.evaluate("()=>document.getAnimations().length") == 0
        page.evaluate(FIN, STATES['again']); page.wait_for_timeout(300)
        assert page.locator('#app .row2 .go.pulse').count() == 1 and page.evaluate("()=>document.getAnimations().length") == 0
        assert page.errors == [], page.errors
    finally:
        c.close()
