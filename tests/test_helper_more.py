"""#312: the Helpers page shows the daily work first; everything rare is under “More ⋯” (a flag in ctx: a later render()
   keeps it open, a fresh visit starts closed, go('helper', {more: 1}) opens it at once). The storage warning stays on the
   main part, a fresh answer to a note puts a dot on “More ⋯” until it is opened, and the Instructions line is gone."""
import functools, http.server, threading, pytest
from conftest import ROOT, open_page
from test_games import REDRAWN

WORK = ['✓ Check the Dholuo', '🎙️ Record Dholuo', '🎙️ Record English', '+ Add our own word', '📖 Find a word and fix it']
RARE = ['⚙️ Settings', 'Save as a file', 'Import', 'Your notes', 'Stage A (listen)', 'without a native speaker']
NOTE = "{at:1764900000000,text:'more stories please',lang:'admin',id:'',c:'abcdefabcdef'}"
HELPER = "()=>{S.helper={name:'Mary',ok:true};S.sentNotes=[" + NOTE + "];delete S.sup;save();helper=true;go('helper')}"

def text(pg): return pg.inner_text('#app')

def more(pg): pg.click('#app .hmore'); pg.wait_for_timeout(100)

def test_more_closed_open_kept_by_render_closed_on_a_new_visit(page):
    page.evaluate(HELPER); page.wait_for_timeout(200)
    t = text(page)
    for s in RARE + ['Instructions:']: assert s not in t, s
    assert page.locator('#skey').count() == 0 and 'More ⋯' in t and 'Try anything you like. Nothing leaves this device until you tap Send.' in t
    for s in WORK + ['Your name and agreement', 'We agree that our corrections', 'Review and send', 'Feedback and ideas',
                     'A mistake or an idea? Tell us, in Dholuo or English.', '💬 Write to Nawiri Pamoja', '📖 The full guide for helpers']:
        assert s in t, s
    assert page.evaluate("()=>{const b=[...document.querySelectorAll('#app button')];return b.at(-1).textContent}") == 'Leave helper mode'
    more(page); t = text(page)
    for s in RARE + ['Super-helpers', 'Files', 'Everything again as a file', 'test English', 'test Dholuo', 'All lessons open', "About this app's Dholuo and voices"]:
        assert s in t, s
    assert 'Instructions:' not in t and page.locator('#skey').count() == 1 and 'Less' in t
    assert page.get_attribute('#app .hmore', 'aria-expanded') == 'true'
    assert page.evaluate("()=>{const b=[...document.querySelectorAll('#app button')];return b.at(-1).textContent}") == 'Leave helper mode'
    # a switch under Settings calls render(): “More” stays open
    on = page.evaluate("()=>!!S.set.openAll"); page.click('#app .chip >> text=All lessons open'); page.wait_for_timeout(100)
    assert page.evaluate("()=>!!S.set.openAll") != on and '⚙️ Settings' in text(page) and page.locator('#skey').count() == 1
    # “Less” closes it; leaving the page and coming back: closed
    more(page); assert '⚙️ Settings' not in text(page)
    more(page); page.evaluate("()=>go('guide')"); page.evaluate("()=>go('helper')"); page.wait_for_timeout(100)
    assert '⚙️ Settings' not in text(page) and 'More ⋯' in text(page)
    # go('helper', {more: 1}) opens it at once
    page.evaluate("()=>go('helper',{more:1})"); assert '⚙️ Settings' in text(page) and page.locator('#skey').count() == 1

@pytest.mark.parametrize('size', [(360, 740), (360, 616)])
@pytest.mark.parametrize('sup', [False, True])
def test_the_five_work_buttons_fit_the_window(browser, app_url, size, sup):
    c, pg = open_page(browser, app_url, viewport={'width': size[0], 'height': size[1]})
    pg.evaluate(REDRAWN)            # the app's second draw (0.8 s after its start) replaces the page: a button measured just then has no box (as #305)
    if sup:
        pg.evaluate("""()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{q:'ani_dog',lang:'luo',opts:[{c:'c1',v:'guok'}]}];save()}""")
    pg.evaluate("()=>{helper=true;go('helper')}"); pg.wait_for_timeout(200)
    if sup: assert '🔔 1 to check' in text(pg)
    for w in WORK:
        b = pg.locator('#app .hl button', has_text=w).bounding_box()
        assert b and b['y'] >= 0 and b['y'] + b['height'] <= size[1] and b['x'] >= 0 and b['x'] + b['width'] <= size[0], (w, b)
    assert pg.errors == [], pg.errors
    c.close()

def test_a_fresh_note_answer_puts_a_dot_on_more(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate("""()=>{window.toasts=[];const t=toast;toast=m=>{toasts.push(m);t(m)};S.helper={name:'Mary',ok:true};
      S.sentNotes=[{at:1764900000000,text:'more stories please',lang:'admin',id:'',c:'abcdefabcdef',st:'done'}];save();helper=true;go('helper')}""")
    pg.wait_for_timeout(200)
    assert pg.evaluate("()=>toasts") == ['✓ Erokamano! 1 of your notes is done.']
    assert pg.locator('#app .hmore .gbadge').count() == 1
    pg.evaluate("()=>render()"); assert pg.locator('#app .hmore .gbadge').count() == 1     # stays until “More” is opened
    more(pg); assert pg.locator('#app .gbadge').count() == 0 and '✓ Done, thanks!' in pg.inner_text('.mynotes')
    more(pg); assert pg.locator('#app .gbadge').count() == 0                                # opened once: gone
    pg.evaluate("()=>go('helper')"); assert pg.locator('#app .gbadge').count() == 0            # the toast was shown already
    assert pg.errors == [], pg.errors
    c.close()

@pytest.fixture
def served():
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    H.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield 'http://127.0.0.1:%d/index.html' % s.server_address[1]
    s.shutdown()

def test_storage_full_shows_with_more_closed(browser, app_url, served):
    c, pg = open_page(browser, served, service_workers='block')
    pg.evaluate("()=>{helper=true;go('helper')}"); pg.wait_for_timeout(100)
    assert pg.inner_text('#offwarn') == '' and not pg.is_visible('#offwarn')
    pg.evaluate("()=>{OFF.full=true;go('helper')}"); pg.wait_for_timeout(100)
    assert '⚠ Storage full: make space on this device' in pg.inner_text('#offwarn') and pg.is_visible('#offwarn')
    assert '⚙️ Settings' not in text(pg) and pg.locator('#offst').count() == 0
    # it stands directly under the new sentence
    assert pg.evaluate("()=>$('offwarn').previousElementSibling.textContent").startswith('Try anything you like.')
    pg.evaluate("()=>go('helper',{more:1})")
    assert 'Storage full' not in pg.inner_text('#offst') and pg.inner_text('#offst').startswith('Ready offline:')
    assert pg.errors == [], pg.errors
    c.close()

def test_no_page_wider_than_the_window_at_320(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 568})
    pg.evaluate(HELPER); pg.wait_for_timeout(200)
    for more_open in [False, True]:
        if more_open: more(pg)
        assert pg.evaluate("()=>document.documentElement.scrollWidth") <= 320, more_open
    assert pg.errors == [], pg.errors
    c.close()

def test_height_of_the_closed_page(browser, app_url):
    """Measured for the pull request (#312: 2,525 px at 360×740 and 1,921 px at 800×1280 before)."""
    for w, h, top in [(360, 740, 1500), (800, 1280, 1300)]:
        c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
        pg.evaluate(HELPER); pg.wait_for_timeout(200)
        end = pg.evaluate("()=>Math.round([...document.querySelectorAll('#app button')].at(-1).getBoundingClientRect().bottom+scrollY)")
        print('Helpers page, “More” closed, %d×%d: %d px' % (w, h, end))
        assert end <= top, (w, h, end)
        c.close()
