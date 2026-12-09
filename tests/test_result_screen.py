"""Issue #163: the result screen after a weak try and on small phones.
Not passed yet (stage B/B2, 1 star): only the big pulsing ↻ and, under it, the white path pill – no ✕ (a big ✕ under the
stars reads as “wrong”). Passed: ↻, ▶ and the pill as before. ▶ (not passed: ↻) is on the screen without scrolling at
360×616 and 320×568 in every state (plain, first booklet 📖 🎉, ☀️ 3/3, both with 💧), at 360×560 at least plain and
not passed; ↻ and ▶ stand side by side from 320 px."""
import pytest
from conftest import open_page
from test_instructions import KID

# finishes unit `id` (LES = the first lesson of stage B that is not a booklet) with `right` of 10 graded answers;
# goal: this is the third lesson today (☀️ 3/3); kept: items right on their re-ask (💧)
FIN = """([id, right, goal, kept])=>{ if(goal){const p=P(); p.last=dayN(); p.today=2; save()}
  const u=id==='LES'?PATH.find(x=>x.stage==='B'&&x.kind!=='BK'):PATH.find(x=>x.id===id);
  ses={u, q:[], i:0, right, graded:10, miss:{}, seen:{}, kept:kept||0, fast:0, ins:{}}; finishSession(); return ses.res}"""
STATES = {'plain': ['LES', 10, 0, 0], 'book': ['B_bk_b01', 10, 0, 0], 'sun': ['LES', 10, 1, 0],
          'both': ['B_bk_b01', 10, 1, 3], 'again': ['LES', 5, 0, 0]}
# what a control shows: its text, with an icon (#58: `icon()` shows a file of design/icons/ui/ instead of the emoji) the
# emoji the icon stands for, which is the icon's aria-label. So the tests name ↻ ▶ ✕ whether or not there is a file.
SIGN = "e=>{const c=e.cloneNode(true);c.querySelectorAll('.ico').forEach(i=>i.replaceWith(i.getAttribute('aria-label')));return c.textContent.trim()}"
BOX = """()=>[...document.querySelectorAll('#app .row2 .go')].map(e=>{const r=e.getBoundingClientRect();
  return {t:(%s)(e), top:r.top, bottom:r.bottom, left:r.left, right:r.right}})""" % SIGN


def buttons(page):
    return page.evaluate("()=>[...document.querySelectorAll('#app button')].map(%s)" % SIGN)


def test_not_passed_yet_has_no_x_but_the_path_pill(page):
    page.evaluate(KID, 'en')
    les = page.evaluate("()=>PATH.find(x=>x.stage==='B'&&x.kind!=='BK').id")
    r = page.evaluate(FIN, STATES['again']); page.wait_for_timeout(100)
    assert r['stars'] == 1 and 'Tem kendo' in page.inner_text('.res')
    assert not any('✕' in b for b in buttons(page)), buttons(page)
    assert '✕' not in page.inner_text('#app')
    go = page.locator('#app .row2 .go')
    assert go.count() == 1 and go.evaluate(SIGN) == '↻' and 'pulse' in go.get_attribute('class') and 'alt' not in go.get_attribute('class')
    pill = page.locator('#app .topath')
    assert pill.count() == 1 and '🛤️' in pill.evaluate(SIGN) and 'Yo' in pill.inner_text() and 'Path' in pill.inner_text()
    # the pill sits under ↻
    assert page.evaluate("()=>document.querySelector('#app .topath').getBoundingClientRect().top >= document.querySelector('#app .row2 .go').getBoundingClientRect().bottom")
    # stars, text and seeds as before
    assert page.locator('.res .stars .off').inner_text() == '⭐⭐' and 'Once more' in page.inner_text('.res') and '+15 🌱' in page.inner_text('.res .gain')
    pill.click(); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'home'
    # ↻ starts the same lesson again
    page.evaluate(FIN, STATES['again']); page.wait_for_timeout(100)
    page.click('#app .row2 .go', force=True); page.wait_for_timeout(200)       # it pulses, so it is never “stable”
    assert page.evaluate("()=>view") != 'res' and page.evaluate("()=>ses.u.id") == les


def test_passed_result_is_unchanged(page):
    page.evaluate(KID, 'en')
    les, nx = page.evaluate("()=>{const u=PATH.find(x=>x.stage==='B'&&x.kind!=='BK'); return [u.id, PATH[u.idx+1].id]}")
    r = page.evaluate(FIN, STATES['plain']); page.wait_for_timeout(100)
    assert r['stars'] == 3 and 'Tem kendo' not in page.inner_text('.res')
    assert [b for b in buttons(page) if b in ('↻', '▶', '✕')] == ['↻', '▶']
    assert 'alt' in page.get_attribute('#app .row2 .go:first-child', 'class')
    assert page.locator('#app .topath').count() == 1
    page.click('#app .row2 .go:not(.alt)'); page.wait_for_timeout(200)
    assert page.evaluate("()=>ses.u.id") == nx
    page.evaluate(FIN, STATES['plain']); page.wait_for_timeout(100)
    page.click('#app .row2 .go.alt'); page.wait_for_timeout(200)
    assert page.evaluate("()=>ses.u.id") == les
    page.evaluate(FIN, STATES['plain']); page.wait_for_timeout(100)
    page.click('#app .topath'); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'home'


@pytest.mark.parametrize('w,h,states', [(360, 616, list(STATES)), (320, 568, list(STATES)), (360, 560, ['plain', 'again'])])
def test_go_on_is_on_the_screen_without_scrolling(browser, app_url, w, h, states):
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        for k in states:
            pg.evaluate(KID, 'en'); r = pg.evaluate(FIN, STATES[k]); pg.wait_for_timeout(100)
            assert bool(r['firstBook']) == (k in ('book', 'both')) and bool(r['goal']) == (k in ('sun', 'both')), (k, r)
            assert bool(r['kept']) == (k == 'both') and (r['stars'] == 1) == (k == 'again'), (k, r)
            assert pg.evaluate("()=>scrollY") == 0
            bs = pg.evaluate(BOX)
            assert [b['t'] for b in bs] == (['↻'] if k == 'again' else ['↻', '▶']), (k, bs)
            assert bs[-1]['bottom'] <= h, (w, h, k, bs)            # ▶ (not passed: ↻) fully visible
            if k != 'again':                                       # ↻ and ▶ in one row, nothing wider than the screen
                assert abs(bs[0]['top'] - bs[1]['top']) < 1 and bs[0]['right'] <= bs[1]['left'], (w, k, bs)
            assert pg.evaluate("()=>document.documentElement.scrollWidth") <= w
            if k == 'both':                                        # 📖 🎉 and ☀️ 🎉 3/3 share one row above the stars
                g = pg.evaluate("""()=>['.res .bookgoal','.res .sungoal','.res .stars'].map(s=>{const r=document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom, r.right]})""")
                assert g[0][0] < g[1][1] and g[1][0] < g[0][1] and max(g[0][1], g[1][1]) <= g[2][0] + 1, g
                assert all(x[2] <= w for x in g), g
            # the plant and the seed count share a line; so do “+N 🌱” and “💧 +N 🌱”
            assert pg.evaluate("""()=>{const a=document.querySelector('.res .seeds .plant').getBoundingClientRect(), b=document.querySelector('.res .seeds .nt').getBoundingClientRect();
              return a.right <= b.left && a.top < b.bottom && b.top < a.bottom}""")
            if k == 'both':
                assert pg.evaluate("""()=>{const k=document.querySelector('.res .kept').getBoundingClientRect(), rg=document.createRange();
                  rg.selectNode(document.querySelector('.res .gain').firstChild); const a=rg.getBoundingClientRect();
                  return a.right <= k.left && a.top < k.bottom && k.top < a.bottom}""")
        assert pg.errors == [], pg.errors
    finally:
        c.close()
