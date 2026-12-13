"""Issue #51: header (logo → main menu, ⚙ → adults' area), the adults' area (#66: Helpers · Learners · What things mean;
#72: ⚙ slides out a side menu, no menu page),
"Me" only for the child, and no dead end on any screen."""
from conftest import open_page

KID = """()=>{S.profiles=[{id:'p1',av:'🦒',name:'Achieng',dir:'en',start:'A',seeds:3000,stars:{},prog:{},last:dayN(),today:2},
  {id:'p2',av:'🐘',name:'Otieno',dir:'luo',start:'C',seeds:12,stars:{},prog:{}}];S.cur=null;delete S.sup;save();helper=false;go('who')}"""


def visible(page, sel):
    return page.locator(sel).count() > 0 and page.locator(sel).first.is_visible()


def test_header_and_main_menu(page):
    page.evaluate(KID)
    # main menu: logo, name, ⚙ – no seeds or ☀️ of the last child, no helper link
    page.evaluate("()=>{S.cur='p1';save();go('who')}"); page.wait_for_timeout(100)
    assert visible(page, '#hhome') and visible(page, 'header h1') and visible(page, '#hstat .hgear')
    h = page.inner_text('header'); assert '🔥' not in h and '☀' not in h and '🦒' not in h and page.locator('header img.emo').count() == 0
    assert 'Jokony' not in page.inner_text('#app') and 'Helpers' not in page.inner_text('#app')
    assert visible(page, '.village')                                                  # Pamoja village stays
    # inside a profile: the animal next to the logo, 🌱 ☀️ and ⚙ on the right (no 🔥: issue #63), no avatar button
    page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(200)
    assert page.locator('#hme img.emo[data-e="🦒"]').count() == 1 and not visible(page, 'header h1')   # the animal as a picture file (#59)
    h = page.inner_text('#hstat'); assert '🔥' not in h and '3000' in h and '☀' in h
    assert page.locator('#hstat .hday i.on').count() == 2 and page.locator('.hav').count() == 0
    assert page.locator('#app .dg').count() == 0                                      # ☀️ left the path
    page.click('#hstat .hday'); page.wait_for_timeout(100); assert '2/3' in page.inner_text('#tip')
    page.click('#tip'); page.click('#hstat span >> nth=0'); page.wait_for_timeout(100); assert '3000' in page.inner_text('#tip')
    page.click('#tip')
    # 🔁 stays a button on the path
    page.evaluate("()=>{P().prog.ani_dog={b:1,d:dayN()-5};save();go('home')}"); page.wait_for_timeout(100)
    assert visible(page, '#app .due')
    # the logo goes to the main menu and ends helper mode
    page.evaluate("()=>{helper=true;QUICK=true}"); page.click('#hhome'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper, QUICK]") == ['who', False, False]
    # super-helper: something to check is only a dot on ⚙, never the number (#147)
    page.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{opts:[{c:'q1'}]},{opts:[{c:'q2'}]}];save();render()}")
    assert page.locator('#hstat .gbadge').count() == 1 and page.inner_text('#hstat .gbadge') == ''
    assert not any(ch.isdigit() for ch in page.inner_text('#hstat .hgear'))
    assert page.get_attribute('#hstat .hgear', 'aria-label').endswith('· new things to check')
    page.evaluate("()=>{REVQ=[];render()}")                                       # nothing open: no dot
    assert page.locator('#hstat .gbadge').count() == 0 and 'new things' not in page.get_attribute('#hstat .hgear', 'aria-label')
    # lessons and two-player are full screen: no header
    page.evaluate("()=>{pickP('p1');openUnit(PATH[0].id)}"); page.wait_for_timeout(200)
    assert not visible(page, 'header')
    page.evaluate("()=>{quitSession();go('duel',{})}"); page.wait_for_timeout(100); assert not visible(page, 'header')
    assert page.errors == [], page.errors


def test_header_fits_320px(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    pg.evaluate(KID)
    pg.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{opts:[{c:'q1'}]}];pickP('p1');P().seeds=13000;save();render()}")
    pg.wait_for_timeout(200)
    for v in ['who', 'home', 'me', 'games', 'dict']:
        pg.evaluate("(v)=>{if(v!=='who')S.cur='p1';go(v)}", v); pg.wait_for_timeout(100)
        r = pg.evaluate("""()=>{const b=e=>e.getBoundingClientRect(), h=b($('hhome')), s=b($('hstat'));
          return [document.documentElement.scrollWidth, Math.max(...[...document.querySelectorAll('header *')].filter(e=>e.offsetParent).map(e=>b(e).right)), h.right <= s.left]}""")
        assert r[0] <= 320 and r[1] <= 320 and r[2], (v, r)
        # the dot does not move ⚙ or wrap the header (#147)
        g = "()=>{const b=document.querySelector('.hgear').getBoundingClientRect();return [b.left,b.top,b.width,$('hdr').offsetHeight,!!document.querySelector('#hstat .gbadge')]}"
        with_dot = pg.evaluate(g); pg.evaluate("()=>{const q=REVQ;REVQ=[];render();REVQ=q}"); without = pg.evaluate(g); pg.evaluate("()=>render()")
        assert with_dot[4] and not without[4] and with_dot[:4] == without[:4], (v, with_dot, without)
    assert pg.errors == [], pg.errors
    c.close()


def sum_gate(page):
    page.fill('#gin', str(page.evaluate("()=>ctx.a*ctx.b"))); page.press('#gin', 'Enter'); page.wait_for_timeout(200)


def menu_open(page):
    return page.locator('#amenu').count() > 0


def pick(page, name):
    page.click('#hstat .hgear'); page.wait_for_timeout(300); page.click('#amenu .aitem >> text=' + name); page.wait_for_timeout(100)


def test_side_menu(page):
    """Issue #72: ⚙ slides out a side menu under the header; ⚙ again, a tap outside or back closes it."""
    page.evaluate(KID); page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(100)
    page.click('#hstat .hgear'); page.wait_for_timeout(300)
    assert menu_open(page) and page.evaluate("()=>view") == 'home'                        # no page: the path stays below
    assert page.locator('#amenu .aitem').count() == 3 and page.locator('#hstat .hgear.on').count() == 1
    assert page.evaluate("()=>[...document.querySelectorAll('#amenu .aitem')].map(b=>b.innerText.replace(/\\s+/g,' ').trim())") == ['✎ Helpers', page.evaluate("()=>tone('👥')") + ' Learners', '🌈 What things mean']
    # under the header, flush with its right edge (= the window edge, minus kept scrollbar space on desktop), big targets; the rest dimmed
    r = page.evaluate("""()=>{const h=$('hdr').getBoundingClientRect(), p=document.querySelector('.apanel').getBoundingClientRect(),
      b=[...document.querySelectorAll('#amenu .aitem')].map(e=>e.getBoundingClientRect().height);
      return [Math.round(p.top-h.bottom), Math.round(h.right-p.right), Math.min(...b), getComputedStyle($('amenu')).backgroundColor]}""")
    assert abs(r[0]) <= 1 and r[1] == 0 and r[2] >= 56 and r[3] != 'rgba(0, 0, 0, 0)', r
    # ⚙ again closes it
    page.click('#hstat .hgear'); page.wait_for_timeout(100)
    assert not menu_open(page) and page.locator('#hstat .hgear.on').count() == 0
    # a tap outside closes it
    page.click('#hstat .hgear'); page.wait_for_timeout(300); page.mouse.click(20, 500); page.wait_for_timeout(100)
    assert not menu_open(page) and page.evaluate("()=>view") == 'home'
    # back closes it first, before anything else
    page.click('#hstat .hgear'); page.wait_for_timeout(300); page.go_back(); page.wait_for_timeout(200)
    assert not menu_open(page) and page.evaluate("()=>view") == 'home'
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'who'
    # on the first screen too (where back otherwise closes the app)
    page.click('#hstat .hgear'); page.wait_for_timeout(300); page.go_back(); page.wait_for_timeout(200)
    assert not menu_open(page) and page.evaluate("()=>view") == 'who'
    # no motion with prefers-reduced-motion
    page.emulate_media(reduced_motion='reduce'); page.click('#hstat .hgear'); page.wait_for_timeout(50)
    assert page.evaluate("()=>getComputedStyle(document.querySelector('.apanel')).animationName") == 'none'
    page.emulate_media(reduced_motion='no-preference'); page.click('#hstat .hgear')
    # super-helper: a dot on ⚙ and on Helpers, no number (#147); the page open is marked
    page.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};REVQ=[{opts:[{c:'q1'}]},{opts:[{c:'q2'}]}];save();go('legend')}")
    page.click('#hstat .hgear'); page.wait_for_timeout(300)
    assert page.inner_text('#hstat .gbadge') == '' and page.locator('#amenu .aitem >> nth=0').locator('.gbadge').count() == 1
    assert not any(ch.isdigit() for ch in page.inner_text('#hstat') + page.inner_text('#amenu'))
    assert page.locator('#amenu .aitem >> nth=1').locator('.gbadge').count() == 0
    assert page.inner_text('#amenu .aitem.on').endswith('What things mean')
    page.click('#amenu .aitem.on'); page.wait_for_timeout(100)
    assert not menu_open(page) and page.evaluate("()=>view") == 'legend'
    assert page.errors == [], page.errors


def test_adults_area(page):
    """Issue #66: Helpers (sum or PIN), Learners (sum only), What things mean (no gate) – opened from the ⚙ side menu (#72)."""
    page.evaluate(KID)
    page.on('dialog', lambda d: d.accept())
    page.evaluate("()=>pickP('p1')")
    # the legend: no gate, one paragraph per symbol, nothing about streaks, no “‹ ⚙️”
    pick(page, 'What things mean')
    assert page.evaluate("()=>[view, helper]") == ['legend', False] and not menu_open(page)
    assert page.locator('.legend p').count() >= 8 and 'Seeds' in page.inner_text('#app') and '🔥' not in page.inner_text('#app')
    assert '🌈 What things mean' in page.inner_text('#app h2') and 'ℹ' not in page.inner_text('#app')
    assert '‹ ⚙' not in page.inner_text('#app') and visible(page, '#hstat .hgear')
    # helpers: the sum (Back returns to where ⚙ was tapped)
    pick(page, 'Helpers'); assert page.evaluate("()=>[view, ctx.to]") == ['gate', 'helper']
    page.click('text=Back'); assert page.evaluate("()=>view") == 'home'
    pick(page, 'Helpers'); sum_gate(page)
    assert page.evaluate("()=>[view, helper]") == ['helper', True]
    t = page.inner_text('#app')
    for s in ['Check the Dholuo', 'Record Dholuo', 'Review and send' if page.evaluate("()=>!!CONFIG.sendUrl") else 'Save as a file',
              'Feedback and ideas', 'Leave helper mode']:
        assert s in t, s
    page.click('#app .hmore'); t = page.inner_text('#app')         # #312: the rare things are under “More ⋯”
    for s in ['Super-helpers', 'Settings', 'All lessons open', 'test English', 'Leave helper mode']:
        assert s in t, s
    for s in ['What the symbols mean', 'skin tone', 'Reading check', '‹ ⚙']:          # moved to the other pages / removed
        assert s not in t, s
    assert page.locator('.lrn').count() == 0
    # Helpers again from inside the Helpers area: back to its overview, helper mode stays on
    page.evaluate("()=>go('recorder',{lang:'luo'})"); pick(page, 'Helpers')
    assert page.evaluate("()=>[view, helper]") == ['helper', True]
    # learners: always the sum, even on a super-helper device (never the PIN); switching pages ends helper mode
    page.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};save()}")
    pick(page, 'Learners'); assert page.evaluate("()=>[view, ctx.to, helper]") == ['gate', 'learners', False]
    sum_gate(page); assert page.evaluate("()=>[view, helper, learnOK]") == ['learners', False, True]
    assert '‹ ⚙' not in page.inner_text('#app')
    page.evaluate("()=>{delete S.sup;save()}")
    # profiles first, the explanation below in short paragraphs
    assert page.evaluate("()=>document.querySelector('.lrn').getBoundingClientRect().top < document.querySelector('.lexp').getBoundingClientRect().top")
    assert page.locator('.lexp p').count() >= 4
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
    assert page.locator('#modal .av:has(img.emo[data-e="🦒"])').count() == 0   # animals are picture files (#59)
    page.click('#modal .av:has(img.emo[data-e="🐸"])'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.profiles[1].av") == '🐸' and not visible(page, '#modal')
    # ⋯ → delete (asks first)
    page.locator('.lrn >> nth=1').locator('.more').click(); page.click('#modal >> text=Delete'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.profiles.map(p=>p.id)") == ['p1'] and page.locator('.lrn').count() == 1
    # Learners marked in the menu; another page and back: the Learners page needs the sum again
    page.click('#hstat .hgear'); page.wait_for_timeout(300); assert page.inner_text('#amenu .aitem.on').endswith('Learners')
    page.click('#amenu .aitem >> text=What things mean'); pick(page, 'Learners'); assert page.evaluate("()=>view") == 'gate'
    page.click('text=Back'); assert page.evaluate("()=>view") == 'home'
    # dictionary from the Helpers page has a way back
    pick(page, 'Helpers'); sum_gate(page)
    page.click('text=Find a word and fix it'); page.wait_for_timeout(100)
    page.click('#app >> text=‹ Helpers'); assert page.evaluate("()=>view") == 'helper'
    page.click('text=Leave helper mode'); assert page.evaluate("()=>[view, helper]") == ['home', False]
    # the PIN's cancel goes back to where ⚙ was tapped too
    page.evaluate("()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};save()}")
    pick(page, 'Helpers'); assert page.evaluate("()=>view") == 'pin'
    page.click('#app >> text=‹ Back'); assert page.evaluate("()=>[view, helper]") == ['home', False]
    page.evaluate("()=>{delete S.sup;save()}")
    # without any profile: ⚙ on the main menu, and back there afterwards
    page.evaluate("()=>{S.profiles=[];S.cur=null;save();go('who')}")
    pick(page, 'Learners'); sum_gate(page)
    assert page.evaluate("()=>view") == 'learners' and 'none yet' in page.inner_text('#app')
    pick(page, 'Helpers'); sum_gate(page)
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
               "learnersGate()", "{learnOK=true;go('learners')}", "go('legend')",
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
    """Philipp's decision in #55, without the menu page since #72: back from the Helpers page goes to where ⚙ was first
    tapped and ends helper mode (like "Leave helper mode"); back inside it (recording, checking, dictionary, guide … → Helpers) keeps it on."""
    page.evaluate(KID); page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(100)
    pick(page, 'Helpers'); page.evaluate("()=>{$('gin').value=ctx.a*ctx.b;gateTry()}"); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper]") == ['helper', True]
    for s in ["go('recorder',{lang:'luo'})", "go('check',{})", "go('dict',{from:'helper'})", "go('guide')", "go('outbox')"]:
        page.evaluate("(s)=>eval(s)", s); page.wait_for_timeout(150)
        page.go_back(); page.wait_for_timeout(200)
        assert page.evaluate("()=>[view, helper]") == ['helper', True], s
    page.evaluate("()=>{QUICK=true}")
    page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper, QUICK]") == ['home', False, False]
    pick(page, 'Helpers'); assert page.evaluate("()=>view") == 'gate'                    # sum again
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'home'   # back from the gate too
    # the Learners and legend pages go back there too; the Learners page then needs the sum again
    page.evaluate("()=>{learnOK=true;go('learners')}"); page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, learnOK]") == ['home', False]
    page.evaluate("()=>go('legend')"); page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'home'
    # switching pages with ⚙ keeps where ⚙ was first tapped
    pick(page, 'What things mean'); pick(page, 'Helpers'); page.evaluate("()=>{$('gin').value=ctx.a*ctx.b;gateTry()}"); page.wait_for_timeout(200)
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>[view, helper]") == ['home', False]
    # from the main menu: back to the main menu, helper mode ends too
    page.evaluate("()=>{helper=false;go('who')}"); page.wait_for_timeout(100)
    pick(page, 'Helpers'); page.evaluate("()=>{$('gin').value=ctx.a*ctx.b;gateTry()}"); page.wait_for_timeout(200)
    page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper]") == ['who', False]
    assert page.errors == [], page.errors
