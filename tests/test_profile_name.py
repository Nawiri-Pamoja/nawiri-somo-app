"""Issue #132: the name of a new profile is required, on its own step (animal → name → way in).
   ▶ (or Enter) with an empty or blank name stays and shows a friendly bubble that goes away when the child types;
   ‹ from the ways in keeps the name; ✎ Rename on the Learners page refuses an empty name the same way."""
from conftest import open_page

HINT = """()=>{const h=$('namehint'); return h ? getComputedStyle(h).visibility : 'none'}"""
GO_Y = """()=>document.querySelector('#app .go').getBoundingClientRect().top"""


def to_name_step(page):
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}")
    page.click('.av.new'); page.wait_for_timeout(100)
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(100)


def test_name_is_required(page):
    to_name_step(page)
    assert page.locator('#pname').count() == 1 and page.locator('.starts').count() == 0
    assert page.get_attribute('#pname', 'placeholder') == 'Nyingi / name'
    assert page.evaluate(HINT) == 'hidden'
    y = page.evaluate(GO_Y)
    # empty: ▶ stays on the name step and shows the hint; ▶ does not move
    page.click('#app .go'); page.wait_for_timeout(100)
    assert page.locator('.starts').count() == 0 and page.evaluate(HINT) == 'visible'
    assert 'Write a name, please' in page.inner_text('#namehint') and page.evaluate(GO_Y) == y
    page.evaluate("()=>render()"); assert page.evaluate(HINT) == 'visible'      # a later render() (e.g. voices loaded) keeps it
    # typing hides the hint
    page.type('#pname', ' '); page.wait_for_timeout(50)
    assert page.evaluate(HINT) == 'hidden'
    # only spaces count as empty (▶ and Enter)
    page.fill('#pname', '   '); page.click('#app .go'); page.wait_for_timeout(100)
    assert page.locator('.starts').count() == 0 and page.evaluate(HINT) == 'visible'
    page.press('#pname', 'Enter'); page.wait_for_timeout(100)
    assert page.locator('.starts').count() == 0 and page.evaluate(HINT) == 'visible'
    # a name: Enter goes to the ways in, the name shown small under the animal
    page.fill('#pname', ' Akinyi '); page.press('#pname', 'Enter'); page.wait_for_timeout(100)
    assert page.locator('.starts button').count() == 3 and page.inner_text('#app .pnm') == 'Akinyi'
    # ‹ goes back to the name step with the name kept, no hint
    page.click('#app .small-link'); page.wait_for_timeout(100)
    assert page.input_value('#pname') == ' Akinyi ' and page.evaluate(HINT) == 'hidden'
    # ▶ goes on; the profile is made with that name
    page.click('#app .go'); page.wait_for_timeout(100)
    page.click('.starts button >> nth=1'); page.click('#app .go'); page.wait_for_timeout(200)   # tap marks, ▶ chooses (#22)
    assert page.evaluate("()=>[view, P().name, P().dir, P().start]") == ['home', 'Akinyi', 'en', 'C']
    assert page.evaluate("()=>JSON.parse(localStorage.np2).profiles[0].name") == 'Akinyi'


def test_name_step_fits_320(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    to_name_step(page); page.click('#app .go'); page.wait_for_timeout(100)
    r = page.evaluate("""()=>{const h=$('namehint').getBoundingClientRect(), g=document.querySelector('#app .go').getBoundingClientRect();
      return [h.left>=0, h.right<=innerWidth, g.top>=h.bottom, document.documentElement.scrollWidth<=innerWidth]}""")
    assert r == [True, True, True, True], r
    assert page.errors == [], page.errors
    c.close()


def test_rename_refuses_an_empty_name(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur=null;save();
      learnOK=true;go('learners');pName('p1')}"""); page.wait_for_timeout(100)
    assert page.get_attribute('#pren', 'placeholder') == 'Nyingi / name' and page.evaluate(HINT) == 'hidden'
    for v in ['', '   ']:
        page.fill('#pren', v); page.click('#modal >> text=✓ Save'); page.wait_for_timeout(100)
        assert page.locator('#pren').count() == 1 and page.evaluate(HINT) == 'visible'
        assert page.evaluate("()=>[S.profiles[0].name, JSON.parse(localStorage.np2).profiles[0].name]") == ['Kid', 'Kid']
    page.type('#pren', 'x'); page.wait_for_timeout(50); assert page.evaluate(HINT) == 'hidden'
    page.fill('#pren', ' Otieno '); page.press('#pren', 'Enter'); page.wait_for_timeout(100)
    assert page.locator('#modal').count() == 0 and page.evaluate("()=>S.profiles[0].name") == 'Otieno'
    assert 'Otieno' in page.inner_text('.lrn')
