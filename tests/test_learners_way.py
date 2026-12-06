"""Learners page (issue #131): under the numbers, on its own line, the way in with the same icon and name as on the
   profile screen; singular “1 lesson”, “1 word”; at 320 px the way-in line does not wrap."""
import pytest
from conftest import open_page

MAKE = """()=>{for(const [d,s,a] of [['en','A','🦁'],['en','C','🐘'],['luo','C','🦒'],['en','B','🐸']]){ctx={av:a,name:'Akinyi Atieno'};mkP(d,s)}
  const p=S.profiles[0]; p.stars={x:1}; p.prog={ani_dog:{b:3}}; save(); learnOK=true; go('learners')}"""
# per row: the numbers line, the way-in line, their boxes and the way-in line's height and line height
ROWS = """()=>[...document.querySelectorAll('.lrn')].map(r=>{const n=r.querySelector('.dt>i:not(.lway)'), w=r.querySelector('.lway'),
  a=n.getBoundingClientRect(), b=w.getBoundingClientRect();
  return {num:n.innerText.replace(/\u00a0/g,' '), nb:/\d (🌱|lesson|word)/.test(n.innerText), way:w.innerText, below:b.top>=a.bottom-1, h:b.height, lh:parseFloat(getComputedStyle(w).lineHeight)}})"""


@pytest.mark.parametrize('width', [320, 412])
def test_way_in_on_its_own_line(browser, app_url, width):
    c, page = open_page(browser, app_url, viewport={'width': width, 'height': 800})
    page.evaluate(MAKE); page.wait_for_timeout(100)
    rows = page.evaluate(ROWS)
    assert [r['way'] for r in rows] == ['🐣 Achako', '📖 Anyalo somo', '🔁 I speak English', 'learns English']
    assert not any(r['nb'] for r in rows), rows                          # a number never stands alone at a line end
    assert all(r['below'] for r in rows)                                  # numbers above, the way in on the next line
    assert all(r['h'] < 1.5 * r['lh'] for r in rows), rows                # one line, also at 320 px
    assert rows[0]['num'].endswith('1 lesson · 1 word') and rows[1]['num'].endswith('0 lessons · 0 words')
    assert 'learns' not in rows[0]['num'] and '🐣 Achako' in page.inner_text('.lexp')   # the legend explains the three
    assert page.errors == [], page.errors
    c.close()
