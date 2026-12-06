"""Stage tiles on the path (issues #133, #27): a stage the child cannot start yet looks locked (dimmed, own symbol,
small 🔒 in the lower right corner, not tappable); Anyalo somo (dir 'en', start 'C') has no stages A and B, B2 is optional."""
from conftest import open_page

TILES = """()=>{go('home');return [...document.querySelectorAll('.stages button')].map(b=>({id:b.dataset.st,on:b.classList.contains('on'),
  lock:b.classList.contains('lock'),dis:b.disabled,lk:!!b.querySelector('.lk'),opt:!!b.querySelector('.stopt'),e:b.querySelector('span').textContent}))}"""

def tiles(page):
    return {t['id']: t for t in page.evaluate(TILES)}

def make(page, d, start):
    page.evaluate("([d,s])=>{S.set.openAll=false;ctx={av:'🦁',name:'Ann'};mkP(d,s)}", [d, start])

def test_new_child_only_first_stage_open(page):
    make(page, 'en', 'A')
    t = tiles(page)
    assert list(t) == ['A', 'B', 'B2', 'C', 'D', 'E', 'F', 'G', 'H']
    assert t['A']['on'] and not t['A']['lock'] and not t['A']['dis'] and not t['A']['lk']
    for s in 'B B2 C D E F G H'.split():
        assert t[s]['lock'] and t[s]['dis'] and t[s]['lk'], s
        assert t[s]['e'] != '🔒'                       # the stage keeps its own symbol
    page.click('.stages button[data-st="C"]', force=True)
    assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'A'   # a closed tile does nothing

def test_stage_opens_after_the_last_lesson_before_it(page):
    make(page, 'en', 'A')
    a = page.evaluate("PATH.filter(u=>u.stage==='A').map(u=>u.id)")
    page.evaluate("ids=>{const p=P();ids.forEach(i=>p.stars[i]=3)}", a[:-1])
    assert tiles(page)['B']['lock']
    page.evaluate("i=>{P().stars[i]=3}", a[-1])
    t = tiles(page)
    assert not t['B']['lock'] and not t['B']['dis'] and not t['B']['lk']
    assert t['B']['on'] and not t['A']['lock']        # the frontier moved to B; A stays open
    assert t['B2']['lock'] and t['C']['lock']
    page.click('.stages button[data-st="A"]')
    assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'A'

def test_open_all_opens_every_stage(page):
    make(page, 'en', 'A')
    page.evaluate("()=>{S.set.openAll=true}")
    assert not any(x['lock'] or x['dis'] or x['lk'] for x in tiles(page).values())
    page.evaluate("()=>{S.set.openAll=false}")

def test_learner_of_dholuo_unchanged_apart_from_the_lock(page):
    make(page, 'luo', 'C')
    t = tiles(page)
    assert list(t) == ['C', 'D', 'E', 'F', 'G', 'H']
    assert t['C']['on'] and not t['C']['lock'] and t['D']['lock'] and not any(x['opt'] for x in t.values())

def test_anyalo_somo_without_a_and_b_b2_optional(page):
    make(page, 'en', 'C')
    t = tiles(page)
    assert list(t) == ['B2', 'C', 'D', 'E', 'F', 'G', 'H']
    assert t['C']['on'] and not t['C']['lock']                    # C is selected on the first visit
    assert not t['B2']['lock'] and not t['B2']['dis'] and t['B2']['opt']
    assert page.inner_text('.stages button[data-st="B2"] .stopt') == 'optional'
    assert sum(x['opt'] for x in t.values()) == 1
    assert t['D']['lock'] and t['D']['dis'] and t['D']['lk']
    page.click('.stages button[data-st="B2"]')                     # B2 opens, its lessons open
    assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'B2'
    assert page.locator('.path .node.lock').count() == 0
    # badges on "Me": no A/B badges, B2 and the others stay
    names = page.evaluate("badges(P()).map(b=>b[1])")
    assert 'Listen finished' not in names and 'Read and write finished' not in names
    assert 'English letters finished' in names and 'First words finished' in names
    page.evaluate("go('me')")
    assert page.locator('.badges button').count() == len(names)

def test_anyalo_somo_next_after_first_c_lesson_is_second_c_lesson(page):
    make(page, 'en', 'C')
    c = page.evaluate("PATH.filter(u=>u.stage==='C').slice(0,2).map(u=>u.id)")
    page.evaluate("i=>{P().stars[i]=3;ses={res:{stars:3,gain:15},u:PATH.find(u=>u.id===i)};go('res')}", c[0])
    assert c[1] in page.get_attribute('.row2 .go:not(.alt)', 'onclick')
    assert page.evaluate("canDo(P()).en")                          # B2 is never required

def test_lock_sits_in_the_lower_right_corner_at_320px(browser, app_url):
    c, page = open_page(browser, app_url, viewport={'width': 320, 'height': 640})
    try:
        make(page, 'en', 'A')
        page.evaluate("go('home')")
        r = page.evaluate("""()=>{const b=document.querySelector('.stages button[data-st="B"]'),l=b.querySelector('.lk'),
          bb=b.getBoundingClientRect(),lb=l.getBoundingClientRect(),op=e=>{let o=1;for(;e;e=e.parentElement)o*=+getComputedStyle(e).opacity;return o};
          return {b:[bb.left,bb.top,bb.right,bb.bottom],l:[lb.left,lb.top,lb.right,lb.bottom],lop:op(l),eop:op(b.querySelector('span'))}}""")
        bl, bt, br, bbot = r['b']; ll, lt, lr, lbot = r['l']
        assert ll >= bl and lr <= br and lt >= bt and lbot <= bbot     # inside the tile
        assert lr > br - 12 and lbot > bbot - 12                       # in its lower right corner
        assert ll > (bl + br) / 2 and lt > (bt + bbot) / 2
        assert r['lop'] == 1 and r['eop'] < .6                         # the lock is not transparent, the tile is dimmed
        assert page.errors == []
    finally:
        c.close()
