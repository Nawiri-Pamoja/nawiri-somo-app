"""Every lesson of the whole path can be played to the end, in both directions, without errors or broken exercises."""
import json, pytest
from conftest import JS

@pytest.mark.parametrize('direction', ['en', 'luo'])
def test_every_lesson_plays(page, direction):
    r = json.loads(page.evaluate((JS / 'play_all.js').read_text(), direction))
    assert r['anom'] == [], sorted(set(r['anom']))[:30]
    assert r['units'] > (200 if direction == 'en' else 120)

def test_books_are_readable_where_they_are_placed(page):
    """Each reading booklet only uses letters taught before it (capital letters only after the capital-letter lessons)."""
    bad = page.evaluate(r"""()=>PATH.filter(u=>u.kind==='BK').map(u=>{const known=new Set(PATH.slice(0,u.idx).filter(x=>x.kind==='LT').map(x=>x.l));
      const caps=PATH.slice(0,u.idx).some(x=>x.kind==='CAP');
      const miss=[].concat(...u.ids.map(I).map(luoOf).map(s=>LG(s.replace(/[^A-Za-z' ]/g,' ')))).filter(g=>g!=="'"&&!known.has(g));
      const capsBad=!caps&&u.ids.map(I).some(it=>/[A-Z]/.test(luoOf(it)));
      return miss.length||capsBad?u.book.id+': '+miss.join(',')+(capsBad?' capitals':''):null}).filter(Boolean)""")
    assert bad == []
    assert page.evaluate("()=>PATH.filter(u=>u.kind==='BK').length") == page.evaluate("()=>BOOKS.length")
