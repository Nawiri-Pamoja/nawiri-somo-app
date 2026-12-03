"""Issue #51: header (logo → main menu, ⚙ → adults' area), the adults' area (helpers · learners · settings),
"Me" only for the child, and no dead end on any screen."""
from conftest import open_page

KID = """()=>{S.profiles=[{id:'p1',av:'🦒',name:'Achieng',dir:'en',start:'A',seeds:3000,stars:{},prog:{},streak:30,last:dayN(),today:2},
  {id:'p2',av:'🐘',name:'Otieno',dir:'luo',start:'C',seeds:12,stars:{},prog:{},streak:0}];S.cur=null;delete S.sup;save();helper=false;go('who')}"""


def visible(page, sel):
    return page.locator(sel).count() > 0 and page.locator(sel).first.is_visible()


def test_header_and_main_menu(page):
    page.evaluate(KID)
    # main menu: logo, name, ⚙ – no streak or seeds of the last child, no helper link
    page.evaluate("()=>{S.cur='p1';save();go('who')}"); page.wait_for_timeout(100)
    assert visible(page, '#hhome') and visible(page, 'header h1') and visible(page, '#hstat .hgear')
    h = page.inner_text('header'); assert '🔥' not in h and '☀' not in h and '🦒' not in h
    assert 'Jokony' not in page.inner_text('#app') and 'Helpers' not in page.inner_text('#app')
    assert visible(page, '.village')                                                  # Pamoja village stays
    # inside a profile: the animal next to the logo, 🔥 🌱 ☀️ and ⚙ on the right, no avatar button
    page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(200)
    assert page.inner_text('#hme') == '🦒' and not visible(page, 'header h1')
    h = page.inner_text('#hstat'); assert '🔥30' in h and '3000' in h and '☀' in h
    assert page.locator('#hstat .hday i.on').count() == 2 and page.locator('.hav').count() == 0
    assert page.locator('#app .dg').count() == 0                                      # ☀️ left the path
    page.click('#hstat .hday'); page.wait_for_timeout(100); assert '2/3' in page.inner_text('#tip')
    page.click('#tip'); page.click('#hstat span >> nth=0'); page.wait_for_timeout(100); assert '30' in page.inner_text('#tip')
    page.click('#tip')
    # 🔁 stays a button on the path
    page.evaluate("()=>{P().prog.ani_dog={b:1,d:dayN()-5};save();go('home')}"); page.wait_for_timeout(100)
    assert visible(page, '#app .due')
    # the logo goes to the main menu and ends helper mode
    page.evaluate("()=>{helper=true;QUICK=true}"); page.click('#hhome'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper, QUICK]") == ['who', False, False]
    # super-helper: the 🔔 count is a badge on ⚙
    page.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{opts:[{c:'q1'}]},{opts:[{c:'q2'}]}];save();render()}")
    assert page.inner_text('#hstat .gbadge') == '2'
    # lessons and two-player are full screen: no header
    page.evaluate("()=>{pickP('p1');openUnit(PATH[0].id)}"); page.wait_for_timeout(200)
    assert not visible(page, 'header')
    page.evaluate("()=>{quitSession();go('duel',{})}"); page.wait_for_timeout(100); assert not visible(page, 'header')
    assert page.errors == [], page.errors


def test_header_fits_320px(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    pg.evaluate(KID)
    pg.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{opts:[{c:'q1'}]}];pickP('p1');P().seeds=13000;P().streak=365;save();render()}")
    pg.wait_for_timeout(200)
    for v in ['who', 'home', 'me', 'games', 'dict']:
        pg.evaluate("(v)=>{if(v!=='who')S.cur='p1';go(v)}", v); pg.wait_for_timeout(100)
        r = pg.evaluate("""()=>{const b=e=>e.getBoundingClientRect(), h=b($('hhome')), s=b($('hstat'));
          return [document.documentElement.scrollWidth, Math.max(...[...document.querySelectorAll('header *')].filter(e=>e.offsetParent).map(e=>b(e).right)), h.right <= s.left]}""")
        assert r[0] <= 320 and r[1] <= 320 and r[2], (v, r)
    assert pg.errors == [], pg.errors
    c.close()


def test_adults_area(page):
    page.evaluate(KID)
    page.on('dialog', lambda d: d.accept())
    page.evaluate("()=>pickP('p1')"); page.click('#hstat .hgear'); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'gate'
    page.click('text=Back'); assert page.evaluate("()=>view") == 'home'                 # back to where ⚙ was tapped
    page.click('#hstat .hgear'); page.fill('#gin', str(page.evaluate("()=>ctx.a*ctx.b"))); page.press('#gin', 'Enter'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper]") == ['helper', True]
    # three parts in this order; everything of the old helper area is still there
    order = page.evaluate("()=>['a-help','a-learn','a-set'].map(id=>$(id).getBoundingClientRect().top)")
    assert order == sorted(order)
    t = page.inner_text('#app')
    for s in ['Check the Dholuo', 'Record Dholuo', 'Review and send' if page.evaluate("()=>!!CONFIG.sendUrl") else 'Save as a file',
              'Feedback and ideas', 'Super-helpers', 'What the symbols mean', 'All lessons open', 'Leave helper mode']:
        assert s in t, s
    # learners: animal, name, ☀️ today, 🔁 due, big reading check (only learners of English reading), small ⋯
    rows = page.locator('.lrn'); assert rows.count() == 2
    assert 'Achieng' in rows.nth(0).inner_text() and '🔁' in rows.nth(0).inner_text()
    assert rows.nth(0).locator('.hday i.on').count() == 2 and rows.nth(1).locator('.hday i.on').count() == 0
    assert rows.nth(0).locator('text=📏 Reading check').count() == 1 and rows.nth(1).locator('text=📏 Reading check').count() == 0
    # ⋯ → rename
    rows.nth(1).locator('.more').click(); page.click('#modal >> text=Rename'); page.fill('#pren', 'Ochieng'); page.click('#modal >> text=Save')
    page.wait_for_timeout(100); assert page.evaluate("()=>S.profiles[1].name") == 'Ochieng' and 'Ochieng' in page.inner_text('#app')
    # ⋯ → change animal (only animals no other child has)
    page.locator('.lrn >> nth=1').locator('.more').click(); page.click('#modal >> text=Change animal')
    assert page.locator('#modal .av >> text=🦒').count() == 0
    page.click('#modal .av >> text=🐸'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.profiles[1].av") == '🐸' and not visible(page, '#modal')
    # ⋯ → delete (asks first)
    page.locator('.lrn >> nth=1').locator('.more').click(); page.click('#modal >> text=Delete'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.profiles.map(p=>p.id)") == ['p1'] and page.locator('.lrn').count() == 1
    # dictionary from here has a way back
    page.click('text=Find a word and fix it'); page.wait_for_timeout(100)
    page.click('#app >> text=‹ Helpers'); assert page.evaluate("()=>view") == 'helper'
    page.click('text=Leave helper mode'); assert page.evaluate("()=>[view, helper]") == ['home', False]
    # without any profile: ⚙ on the main menu, and back there afterwards
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}")
    page.click('#hstat .hgear'); page.fill('#gin', str(page.evaluate("()=>ctx.a*ctx.b"))); page.press('#gin', 'Enter'); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'helper' and 'none yet' in page.inner_text('#app')
    page.click('text=Leave helper mode'); assert page.evaluate("()=>[view, helper]") == ['who', False]
    assert page.errors == [], page.errors


def test_me_is_only_for_the_child(page):
    page.evaluate(KID); page.evaluate("()=>{pickP('p1');go('me')}"); page.wait_for_timeout(100)
    t = page.inner_text('#app')
    assert 'Change learner' not in t and 'Jokony' not in t and 'Helpers' not in t and page.locator('#app .chip').count() == 0
    assert visible(page, '.plant') and visible(page, '.stats') and visible(page, '.badges')
    assert page.evaluate("()=>[...document.querySelectorAll('#nav button')].map(b=>b.innerText.split('\\n').pop())") == ['Path', 'Play', 'Words', 'Me']
    assert page.errors == [], page.errors


def test_no_dead_end_on_any_screen(page):
    page.evaluate(KID); page.evaluate("()=>pickP('p1')")
    D, ST = page.evaluate("()=>[PATH.find(u=>u.kind==='D').id, PATH.find(u=>u.kind==='ST').id]")
    # games inside "Play" keep the bottom bar, with Play active
    for v in ["go('list',{k:'D'})", "go('list',{k:'ST'})", "go('list',{k:'T'})", "go('memory',{})"]:
        page.evaluate("(v)=>eval(v)", v); page.wait_for_timeout(100)
        assert visible(page, '#nav') and page.inner_text('#nav button.on').endswith('Play'), v
    # dialogue and story from the path: ✕ top left → path; from the list in "Play": ✕ → that list
    for u in [D, ST]:
        page.evaluate("(u)=>{go('home');openUnit(u)}", u); page.wait_for_timeout(100)
        page.click('#app .xtop'); assert page.evaluate("()=>view") == 'home'
        page.evaluate("(u)=>{go('list',{k:PATH.find(x=>x.id===u).kind});openUnit(u,ctx.k)}", u); page.wait_for_timeout(100)
        page.click('#app .xtop'); assert page.evaluate("()=>view") == 'list'
        page.evaluate("(u)=>openUnit(u,'D')", u); page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'list'
    # every screen: a way out on screen (logo in the header, or ✕ when full screen) and the back button works
    screens = ["go('home')", "go('games')", "go('dict')", "go('me')", "go('list',{k:'D'})", "go('memory',{})",
               "openUnit('%s')" % D, "openUnit('%s')" % ST, "go('newp',{step:1})", "go('newp',{step:2,av:'🐸'})",
               "{ses={res:{stars:2,gain:7},u:{id:null,en:'Review'}};go('res')}", "helperGate()", "{helper=true;go('helper')}",
               "go('dict',{from:'helper'})", "go('guide')", "go('check',{})", "go('recorder',{lang:'luo'})", "go('outbox')",
               "{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};helper=false;go('pin',{mode:'open'})}", "{delete S.sup;go('who')}"]
    for s in screens:
        page.evaluate("(s)=>{closeModal();eval(s)}", s); page.wait_for_timeout(150)
        v = page.evaluate("()=>view")
        assert visible(page, '#hhome') and visible(page, '#hstat .hgear'), s
        if v != 'who': assert page.evaluate("()=>!!backTarget()"), s
    for s in ["openUnit(PATH[0].id)", "go('duel',{})"]:
        page.evaluate("(s)=>{closeModal();eval(s)}", s); page.wait_for_timeout(150)
        assert visible(page, '.x') or visible(page, '.dmid button'), s
        assert page.evaluate("()=>!!backTarget()"), s
    assert page.errors == [], page.errors


def test_back_key_ends_helper_mode_only_when_leaving(page):
    """Philipp's decision in #55: back from the adults' area to a child's screen ends helper mode (like "Leave helper
    mode"); back inside the area (recording, checking, dictionary, guide … → overview) keeps it on."""
    page.evaluate(KID); page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(100)
    page.click('#hstat .hgear'); page.wait_for_timeout(150); page.evaluate("()=>{$('gin').value=ctx.a*ctx.b;gateTry()}"); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper]") == ['helper', True]
    for s in ["go('recorder',{lang:'luo'})", "go('check',{})", "go('dict',{from:'helper'})", "go('guide')", "go('outbox')"]:
        page.evaluate("(s)=>eval(s)", s); page.wait_for_timeout(150)
        page.go_back(); page.wait_for_timeout(200)
        assert page.evaluate("()=>[view, helper]") == ['helper', True], s
    page.evaluate("()=>{QUICK=true}")
    page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper, QUICK]") == ['home', False, False]
    page.click('#hstat .hgear'); page.wait_for_timeout(100); assert page.evaluate("()=>view") == 'gate'   # sum again
    # from the main menu: back to the main menu, helper mode ends too
    page.evaluate("()=>{helper=false;go('who')}"); page.wait_for_timeout(100)
    page.click('#hstat .hgear'); page.wait_for_timeout(150); page.evaluate("()=>{$('gin').value=ctx.a*ctx.b;gateTry()}"); page.wait_for_timeout(200)
    page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper]") == ['who', False]
    assert page.errors == [], page.errors
