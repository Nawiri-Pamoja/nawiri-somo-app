"""Issue #35: 24 animals; when all are taken, a child gets an animal again with a coloured ring (p.ring),
shown wherever the animal is shown. The "+" screen is never a dead end."""
from conftest import open_page

# the animals are picture files (#59): <img class="emo" data-e="🦁">
AV = '#%s .av:has(img.emo[data-e="%s"])'
FULL = """(n)=>{S.profiles=AVS.slice(0, n).map((a, i)=>({id:'p'+i, av:a, name:'K'+i, dir:'en', start:'A', seeds:0, stars:{}, prog:{}}));
  S.cur=null;save();helper=false;go('who')}"""


def new_child(page, av):
    page.evaluate("()=>go('who')"); page.click('.av.new'); page.wait_for_timeout(100)
    page.locator(AV % ('app', av)).first.click(); page.wait_for_timeout(100)
    page.fill('#pname', 'Kid'); page.click('.go'); page.wait_for_timeout(100)     # the name is required (#132)
    page.click('#app .go'); page.wait_for_timeout(200)                          # ▶ with 🐣 Achako marked (#22)
    return page.evaluate("()=>[P().av, P().ring || 0]")


def test_24_animals_then_rings(page):
    assert page.evaluate("()=>[AVS.length, new Set(AVS).size]") == [24, 24]
    # 16 old profiles (no ring): the "+" screen still has the 8 new animals, without a ring
    page.evaluate(FULL, 16); page.click('.av.new'); page.wait_for_timeout(100)
    assert page.locator('#app .avs .av').count() == 8 and page.locator('#app .ring').count() == 0
    # all 24 taken: every animal again, each with a ring
    page.evaluate(FULL, 24); page.click('.av.new'); page.wait_for_timeout(100)
    assert page.locator('#app .avs .av').count() == 24 and page.locator('#app .avs .av .ring').count() == 24
    # the 25th child is made and has a ring
    assert new_child(page, '🦁') == ['🦁', 1]
    assert page.locator('#hme .ring').count() == 1 and page.locator('#hme .ring img.emo[data-e="🦁"]').count() == 1   # header, next to the logo
    assert page.locator('#nav .ring').count() == 1                                                 # "Me" in the bottom bar
    page.evaluate("()=>go('me')"); assert page.locator('#app .pic .ring').count() == 1
    # main menu: the ringed 🦁 and the old 🦁 without a ring
    page.evaluate("()=>go('who')"); page.wait_for_timeout(100)
    assert page.locator('#app .av .ring').count() == 1 and page.locator(AV % ('app', '🦁')).count() == 2
    # Learners page
    page.evaluate("()=>go('learners')"); assert page.locator('.lrn .dp .ring').count() == 1
    # a second ringed lion gets another colour; the other animals still offer ring 1
    page.evaluate("()=>go('newp',{step:1})")
    assert page.evaluate("()=>freeAvs().find(c=>c.av==='🦁').ring") == 2 and page.evaluate("()=>freeAvs().find(c=>c.av==='🐘').ring") == 1
    assert new_child(page, '🦁') == ['🦁', 2]
    page.evaluate("()=>go('who')")
    cols = page.evaluate("()=>[...document.querySelectorAll('#app .av .ring')].map(e=>e.style.getPropertyValue('--rc'))")
    assert len(cols) == 2 and cols[0] != cols[1]
    # an animal becomes free again (a profile was deleted): only the free one, without a ring
    page.evaluate("()=>{S.profiles=S.profiles.filter(p=>p.av!=='🐄');save();go('newp',{step:1})}")
    assert page.locator('#app .avs .av').count() == 1 and page.locator('#app .ring').count() == 0


def test_change_animal_keeps_or_drops_the_ring(page):
    page.evaluate(FULL, 24)
    page.evaluate("()=>{S.profiles.push({id:'px', av:'🦁', ring:1, name:'R', dir:'en', start:'A', seeds:0, stars:{}, prog:{}});save()}")
    page.evaluate("()=>pAnimal('px')"); page.wait_for_timeout(100)
    assert page.locator('#modal .av.on .ring').count() == 1                                       # its own animal, marked
    page.evaluate("()=>{S.profiles=S.profiles.filter(p=>p.id!=='p5');save();pAnimal('px')}")      # 🐇 is free again
    page.locator(AV % ('modal', page.evaluate("()=>AVS[5]"))).first.click(); page.wait_for_timeout(100)
    assert page.evaluate("()=>{const p=S.profiles.find(p=>p.id==='px');return [p.av, 'ring' in p]}") == [page.evaluate("()=>AVS[5]"), False]


def test_old_profile_without_ring_loads(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate("""()=>{localStorage.setItem('np2', JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('np2')||'{}'),
      {profiles:[{id:'p1',av:'🦒',name:'Old',dir:'en',start:'A',seeds:5,stars:{},prog:{}}], cur:'p1'})))}""")
    pg.reload(); pg.wait_for_timeout(500)
    pg.evaluate("()=>go('home')"); pg.wait_for_timeout(100)
    assert pg.locator('#hme img.emo[data-e="🦒"]').count() == 1 and pg.locator('.ring').count() == 0
    assert pg.errors == [], pg.errors
    c.close()


def test_ring_fits_320px(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    pg.evaluate(FULL, 24)
    pg.evaluate("()=>{S.profiles.push({id:'px', av:'🦒', ring:1, name:'Achieng', dir:'en', start:'A', seeds:13000, stars:{}, prog:{}, last:dayN(), today:2});S.cur='px';save()}")
    for v in ['who', 'newp', 'home', 'me']:
        pg.evaluate("(v)=>{S.cur='px';go(v, v==='newp'?{step:1}:{})}", v); pg.wait_for_timeout(100)
        r = pg.evaluate("""()=>{const b=e=>e.getBoundingClientRect(), h=b($('hhome')), s=b($('hstat'));
          return [document.documentElement.scrollWidth, Math.max(...[...document.querySelectorAll('header *')].filter(e=>e.offsetParent).map(e=>b(e).right)), h.right <= s.left]}""")
        assert r[0] <= 320 and r[1] <= 320 and r[2], (v, r)
    assert pg.locator('#hme .ring').count() == 1
    assert pg.errors == [], pg.errors
    c.close()
