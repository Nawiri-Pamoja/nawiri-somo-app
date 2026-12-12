"""Issue #313 (decided by Philipp, 12 Dec 2026; replaces the required name of #132): the name of a new profile is
   optional, on its own step (animal → name → way in). ▶ and Enter go on also with an empty or blank field, no bubble;
   the field is not focused by itself, so on a device the keyboard does not cover ▶; ‹ from the ways in keeps the name;
   ✎ Rename on the Learners page saves an empty field as no name. A profile without a name (also an old one without the
   field) shows everywhere without a gap and without “undefined”."""
from conftest import open_page

PH = 'Nyingi / name (not needed)'


def to_name_step(page):
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}")
    page.click('.av.new'); page.wait_for_timeout(100)
    page.locator('#app .avs .av').first.click(); page.wait_for_timeout(150)


def test_empty_or_blank_name_goes_on(page):
    for value, how in [('', 'go'), ('', 'enter'), ('   ', 'go'), ('   ', 'enter')]:
        to_name_step(page)
        assert page.locator('#pname').count() == 1 and page.locator('.starts').count() == 0
        assert page.get_attribute('#pname', 'placeholder') == PH
        assert page.locator('#namehint').count() == 0
        page.fill('#pname', value)
        if how == 'go':
            page.click('#app .go')
        else:
            page.press('#pname', 'Enter')
        page.wait_for_timeout(100)
        assert page.locator('.starts button').count() == 3, (value, how)
        # no name: only the animal, no empty line that moves the cards
        assert page.locator('#app .pnm').count() == 0 and 'undefined' not in page.inner_text('#app')
        page.click('#app .go'); page.wait_for_timeout(200)                     # 🐣 Achako is marked (#22)
        assert page.evaluate("()=>[view, P().name, P().dir, P().start]") == ['home', '', 'en', 'A'], (value, how)
        assert page.evaluate("()=>JSON.parse(localStorage.np2).profiles[0].name") == ''
    assert page.errors == [], page.errors


def test_name_field_is_not_focused_by_itself(page):
    to_name_step(page); page.wait_for_timeout(300)                              # the old focus came after 50 ms
    assert page.evaluate("()=>document.activeElement && document.activeElement.id") != 'pname'
    page.click('#pname'); assert page.evaluate("()=>document.activeElement.id") == 'pname'   # a tap still focuses it


def test_go_fits_the_window_on_the_name_step(browser, app_url):
    for w, h in ((320, 568), (360, 560)):
        c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
        to_name_step(page)
        r = page.evaluate("""()=>{const g=document.querySelector('#app .go').getBoundingClientRect();
          return [g.top>=0, g.left>=0, g.right<=innerWidth, g.bottom<=innerHeight, document.documentElement.scrollWidth<=innerWidth]}""")
        assert r == [True] * 5, (w, h, r)
        assert page.errors == [], page.errors
        c.close()


def test_typed_name_is_kept_trimmed_and_cut(page):
    to_name_step(page)
    page.fill('#pname', ' Akinyi '); page.press('#pname', 'Enter'); page.wait_for_timeout(100)
    assert page.locator('.starts button').count() == 3 and page.inner_text('#app .pnm') == 'Akinyi'
    # ‹ goes back to the name step with the name kept
    page.click('#app .small-link'); page.wait_for_timeout(100)
    assert page.input_value('#pname') == ' Akinyi '
    page.click('#app .go'); page.wait_for_timeout(100)
    page.click('.starts button >> nth=1'); page.click('#app .go'); page.wait_for_timeout(200)   # tap marks, ▶ chooses (#22)
    assert page.evaluate("()=>[view, P().name, P().dir, P().start]") == ['home', 'Akinyi', 'en', 'C']
    assert page.evaluate("()=>JSON.parse(localStorage.np2).profiles[0].name") == 'Akinyi'
    # more than 16 characters: cut as before (the field's maxlength, and mkP() for a name set otherwise)
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('newp',{step:3,av:'🦁',ring:0,name:'  Abcdefghijklmnopqrst '})}")
    page.click('#app .go'); page.wait_for_timeout(200)
    assert page.evaluate("()=>P().name") == 'Abcdefghijklmnop'
    assert page.errors == [], page.errors


def test_rename_saves_an_empty_name(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur=null;save();
      learnOK=true;go('learners');pName('p1')}"""); page.wait_for_timeout(100)
    assert page.get_attribute('#pren', 'placeholder') == PH and page.locator('#namehint').count() == 0
    page.fill('#pren', ' Otieno '); page.press('#pren', 'Enter'); page.wait_for_timeout(100)
    assert page.locator('#modal').count() == 0 and page.evaluate("()=>S.profiles[0].name") == 'Otieno'
    assert 'Otieno' in page.inner_text('.lrn')
    for v in ['   ', '']:
        page.evaluate("()=>pName('p1')"); page.wait_for_timeout(100)
        page.fill('#pren', v); page.click('#modal >> text=✓ Save'); page.wait_for_timeout(100)
        assert page.locator('#modal').count() == 0
        assert page.evaluate("()=>[S.profiles[0].name, JSON.parse(localStorage.np2).profiles[0].name]") == ['', '']
        assert page.inner_text('.lrn b').strip() == '–'
    assert page.errors == [], page.errors


NAMELESS = [{'id': 'p1', 'av': '🦁', 'name': '', 'dir': 'en', 'start': 'A', 'seeds': 5, 'stars': {}, 'prog': {}},
            {'id': 'p2', 'av': '🐘', 'dir': 'en', 'start': 'C', 'seeds': 0, 'stars': {}, 'prog': {}}]


def test_stored_profiles_without_a_name_show_everywhere(page):
    """A stored profile with name '' and an old one without the field: first screen, “Me”, the Learners page, its ⋯ sheet
    and the delete question, without an error and without “undefined”."""
    page.evaluate("""ps=>{const d=JSON.parse(localStorage.np2||'{}'); d.profiles=ps; d.cur=null; localStorage.np2=JSON.stringify(d)}""", NAMELESS)
    page.reload(); page.wait_for_timeout(300)
    page.evaluate("()=>go('who')"); page.wait_for_timeout(100)
    assert page.locator('#app .av:not(.new)').count() == 2 and page.locator('#app .avn').count() == 0
    assert 'undefined' not in page.inner_text('#app')
    for id in ['p1', 'p2']:
        page.evaluate("id=>{S.cur=id;go('me')}", id); page.wait_for_timeout(100)
        assert page.locator('#app .card .tt').count() == 0 and 'undefined' not in page.inner_text('#app')
    page.evaluate("()=>{S.cur=null;learnOK=true;go('learners')}"); page.wait_for_timeout(100)
    assert [t.strip() for t in page.locator('.lrn .dt > b').all_inner_texts()] == ['–', '–']
    assert 'undefined' not in page.inner_text('#app')
    msgs = []
    page.on('dialog', lambda d: (msgs.append(d.message), d.dismiss()))
    for id in ['p1', 'p2']:
        page.evaluate("id=>pMenu(id)", id); page.wait_for_timeout(100)
        assert page.locator('#modal .tt').count() == 0 and 'undefined' not in page.inner_text('#modal')
        page.click('#modal >> text=Delete'); page.wait_for_timeout(100)
        page.evaluate("()=>closeModal()")
    assert msgs == ['Delete 🦁 and all progress?', 'Delete 🐘 and all progress?'], msgs
    assert page.evaluate("()=>S.profiles.length") == 2                          # dismissed: nothing deleted
    assert page.errors == [], page.errors
