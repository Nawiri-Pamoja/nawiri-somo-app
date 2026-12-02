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

def test_stage_a_never_turns_into_reading(page):
    """Without any English voice or recording, stage A is skipped (empty), never offered as text; a voice brings it back."""
    r = page.evaluate("""()=>{ ctx={av:'🦁',name:'T'}; mkP('en','A'); S.set.entts=true; V.en=null;
      const u=PATH.find(x=>x.stage==='A'&&x.kind==='L'), none=sessionFor(u).length, hv=hasEnVoice();
      V.en={name:'t',lang:'en-GB'}; const q=sessionFor(u), modes=new Set(q.filter(e=>e.t==='pick').map(e=>e.mode)), ok=hasEnVoice();
      q.filter(e=>e.t==='pick').forEach(e=>{e.st=null; const [a,b]=resolveMode(e); modes.add(a+'>'+b)});
      return {none,hv,ok,n:q.length,modes:[...modes]} }""")
    assert r['none'] == 0 and not r['hv'] and r['ok'] and r['n'] > 0 and r['modes'] == ['a>p'], r
