"""Issue #227: the end of the memory game. After the last pair 🎉, ↻ and ▶ were under or behind the bottom bar on every
window size (the child won and saw no button). Now the card is low (small 🎉, ↻ and ▶ side by side) and, where board and
card do not fit above the bar together, the page moves the card above the bar by itself; where they fit, nothing moves.
The board while the game is played is unchanged."""
import pytest
from conftest import open_page
from test_games import SETUP

SIZES = [(360, 740), (412, 915), (360, 616), (360, 560), (320, 568), (1024, 768)]
LEVELS = {'hear': ['A', [], 'A'], 'read': ['B', ['a', 'm', 'o', 't', 'i', 'k', 'u', 'n', 'l', 'e', 'p', 'r'], 'many'],
          'en': ['C', [], 'many']}
# a stage-A child who has met exactly four picture words (the smallest game: four pairs)
FOUR = """()=>{ctx={av:'🦁'};mkP('en','A');const p=P();
  const ws=apart([].concat(...PATH.filter(u=>u.stage==='A'&&u.kind==='L').map(u=>u.ids)).map(I).filter(it=>it.picOk)
    .filter((it,i,a)=>a.findIndex(x=>x.pic===it.pic)===i),4);
  ws.forEach(it=>p.prog[it.id]={b:0,d:dayN()+5});save();go('games')}"""
READY = "() => [...document.querySelectorAll('#app img')].every(i => i.complete) && document.fonts.status === 'loaded'"
BOARD = """()=>{const r=document.querySelector('#app .mem').getBoundingClientRect();return [r.top+scrollY,r.bottom+scrollY,r.left,r.right]}"""
# a new game, every pair but the last found with the real handler flip()
PLAY = """()=>{go('memory',{});const pairs={};ctx.cards.forEach((c,i)=>(pairs[c.id]=pairs[c.id]||[]).push(i));window._last=Object.keys(pairs).pop();
  Object.keys(pairs).filter(id=>id!==window._last).forEach(id=>{flip(pairs[id][0]);flip(pairs[id][1])});
  window._pair=pairs[window._last];return {n:Object.keys(pairs).length,cards:ctx.cards.length}}"""
LAST = "()=>{flip(window._pair[0]);flip(window._pair[1]);return scrollY}"
# waits until the page has stopped moving (the smooth scroll has ended), then the boxes in the window
SETTLE = """()=>new Promise(res=>{let y=-1,n=0,t=0;const f=()=>{if(scrollY===y)n++;else{n=0;y=scrollY}if(n>=20||++t>600)res(scrollY);else requestAnimationFrame(f)};requestAnimationFrame(f)})"""
BOX = """()=>{const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return {t:b.top,b:b.bottom,l:b.left,r:b.right}};
  return {y:scrollY,W:innerWidth,H:innerHeight,nav:document.querySelector('#nav').getBoundingClientRect().top,card:r('#app .mem~.card'),
    tada:r('#app .mem~.card .pic'),again:r('#app .mem~.card .go.alt'),play:r('#app .mem~.card .go:not(.alt)'),won:ctx.matched.size===ctx.cards.length/2}}"""


OPEN = "()=>Date.now()-ctx.wonAt>=MEM_WAIT"      # ↻ and ▶ take taps again (0.8 s after the last pair)


def phone(browser, app_url, w, h, **kw):
    mobile = {'has_touch': True, 'is_mobile': True} if w < 700 else {}       # a phone: no scrollbar
    return open_page(browser, app_url, viewport={'width': w, 'height': h}, **mobile, **kw)


def win(pg):
    """Plays a game to the last pair; returns the board's box (on the page) before the last pair and the boxes after it."""
    g = pg.evaluate(PLAY); pg.wait_for_function(READY)
    before = pg.evaluate(BOARD)
    pg.evaluate(LAST); pg.wait_for_timeout(300); pg.evaluate(SETTLE)
    return g, before, pg.evaluate(BOX)


def check_end(b, where):
    assert b['won'] and b['card'], where
    for k in ('tada', 'again', 'play'):                                       # wholly inside the window, above the bar
        e = b[k]
        assert e['t'] >= 0 and e['b'] <= b['nav'] and e['l'] >= 0 and e['r'] <= b['W'], (where, k, b)
    assert b['card']['t'] >= 0 and b['card']['b'] <= b['nav'], (where, b)
    assert abs(b['again']['t'] - b['play']['t']) < 1 and b['again']['r'] <= b['play']['l'], (where, b)   # side by side


@pytest.mark.parametrize('w,h', SIZES, ids=lambda s: str(s))
def test_end_of_the_game_is_above_the_bottom_bar(browser, app_url, w, h):
    """Before: ▶ below or behind the bar at every size, ↻ too on most; at 360×616, 360×560, 320×568, 1024×768 not even 🎉."""
    c, pg = phone(browser, app_url, w, h)
    try:
        for lv, setup in LEVELS.items():
            pg.evaluate(SETUP, setup); pg.wait_for_timeout(50)
            pg.evaluate("()=>go('memory',{})"); pg.wait_for_function(READY); fresh = pg.evaluate(BOARD)   # a new game, every card face down
            g, before, b = win(pg)
            where = (w, h, lv)
            assert g == {'n': 6, 'cards': 12} and pg.evaluate("()=>ctx.lv") == lv, where
            # the board while the game is played: where it was at the start of the game (pictures and Dholuo words keep
            # their square cards; English text may make a row higher, as before)
            assert before[0] == fresh[0] and before[2:] == fresh[2:], (where, fresh, before)
            if lv != 'en':
                assert before == fresh, (where, fresh, before)
            check_end(b, where)
            fits = b['card']['b'] + b['y'] + 6 <= b['nav']                   # board and card fit above the bar together
            assert (b['y'] == 0) == fits, (where, b)                         # the page moves only where they do not
            if (w, h) == (412, 915):
                assert fits and b['y'] == 0, (where, b)
    finally:
        assert pg.errors == [], pg.errors
        c.close()


@pytest.mark.parametrize('w,h', [(360, 740), (360, 560)], ids=lambda s: str(s))
def test_four_pairs(browser, app_url, w, h):
    """The smallest game (8 cards). Before: ▶ behind the bar at 360×740, nothing free at 360×560."""
    c, pg = phone(browser, app_url, w, h)
    try:
        pg.evaluate(FOUR); pg.wait_for_timeout(50)
        g, _, b = win(pg)
        assert g == {'n': 4, 'cards': 8}, g
        check_end(b, (w, h))
        if (w, h) == (360, 740):
            assert b['y'] == 0, b                                            # fits: nothing moves
    finally:
        assert pg.errors == [], pg.errors
        c.close()


def test_page_scrolled_down_before_the_last_pair(browser, app_url):
    """At 360×560 the lowest row is partly behind the bar, so a child scrolls down to play it: the card still lands above the bar."""
    c, pg = phone(browser, app_url, 360, 560)
    try:
        pg.evaluate(SETUP, LEVELS['hear']); pg.evaluate(PLAY); pg.wait_for_function(READY)
        pg.evaluate("()=>scrollTo(0,document.documentElement.scrollHeight)"); pg.wait_for_timeout(100)
        assert pg.evaluate("()=>scrollY") > 0
        pg.evaluate(LAST); pg.wait_for_timeout(300); pg.evaluate(SETTLE)
        check_end(pg.evaluate(BOX), 'scrolled')
    finally:
        assert pg.errors == [], pg.errors
        c.close()


def test_reduced_motion_moves_at_once(browser, app_url):
    c, pg = phone(browser, app_url, 360, 560, reduced_motion='reduce')
    try:
        pg.evaluate(SETUP, LEVELS['hear']); pg.evaluate(PLAY); pg.wait_for_function(READY)
        assert pg.evaluate(LAST) > 0                                          # moved in the same task, no animation
        check_end(pg.evaluate(BOX), 'reduced motion')
    finally:
        assert pg.errors == [], pg.errors
        c.close()


def test_again_and_play_do_what_they_did(browser, app_url):
    c, pg = phone(browser, app_url, 360, 560)
    try:
        pg.evaluate(SETUP, LEVELS['hear'])
        seeds = pg.evaluate("()=>P().seeds")
        win(pg)
        assert pg.evaluate("()=>P().seeds") == seeds + pg.evaluate("()=>SEEDS.game")      # once, as before
        pg.wait_for_function(OPEN)
        pg.click('#app .mem~.card .go.alt'); pg.wait_for_timeout(100)               # ↻ a new game
        assert pg.evaluate("()=>view") == 'memory' and pg.locator('#app .mem~.card').count() == 0
        assert pg.evaluate("()=>ctx.matched.size===0&&ctx.cards.length===12&&scrollY===0")
        assert pg.locator('#app .mc:not(.up)').count() == 12
        win(pg); pg.wait_for_function(OPEN)
        pg.click('#app .mem~.card .go:not(.alt)'); pg.wait_for_timeout(100)        # ▶ back to "Play"
        assert pg.evaluate("()=>view") == 'games' and pg.locator('#app .tile[data-g=memory]').count() == 1
    finally:
        assert pg.errors == [], pg.errors
        c.close()


def test_a_second_tap_right_after_the_last_pair_does_nothing(browser, app_url):
    """Review of #227: ↻ and ▶ come to stand where the lowest row of cards was, 0.1 to 0.2 s after the tap on the last card.
    A tap on them in the first 0.8 s is ignored (the child sees 🎉 and hears the word); after that they work."""
    for w, h in ((360, 560), (360, 740)):
        c, pg = phone(browser, app_url, w, h)
        try:
            pg.evaluate(SETUP, LEVELS['hear']); pg.evaluate(PLAY); pg.wait_for_function(READY)
            seeds = pg.evaluate("()=>P().seeds")
            # the last pair, and at once a tap on ▶ and on ↻ (their own click handlers)
            r = pg.evaluate("""()=>{flip(window._pair[0]);flip(window._pair[1]);const me=ctx;
              document.querySelector('#app .mwon .go:not(.alt)').click();document.querySelector('#app .mwon .go.alt').click();
              return [view,ctx===me,ctx.matched.size===ctx.cards.length/2,!!document.querySelector('#app .mwon')]}""")
            assert r == ['memory', True, True, True], (w, h, r)
            assert pg.evaluate("()=>P().seeds") == seeds + pg.evaluate("()=>SEEDS.game")
            pg.wait_for_function(OPEN); pg.evaluate(SETTLE)
            pg.click('#app .mwon .go:not(.alt)'); pg.wait_for_timeout(100)
            assert pg.evaluate("()=>view") == 'games', (w, h)
            assert pg.errors == [], pg.errors
        finally:
            c.close()

