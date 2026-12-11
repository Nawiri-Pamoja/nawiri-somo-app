"""Issue #285 (from the review of #281): the last ▶, ↻ and ✕ that children see draw the control icons (`icon('next')`,
`icon('again')`, `icon('close')`, design/icons/ui/), as the result screen and the exercises do since #273 and #275, so a
child never meets two different signs for the same thing. The places: the memory game won (↻ ▶), the two-player middle
bar (✕, after a win ✕ ↻; also the locked game's ✕), the writing board's grey ▶ after misses (`.skip.wnext`), the end of a
dialogue (“✓ ▶”) and of a story (“❓ ▶”), and the reading check's result (▶). Found by the reviewer of this change, not
in the issue's table: the ✕ top left of every dialogue and story (`xBack()`), the locked memory game's ✕ (`gameLock()`)
and the ✕ that closes the letters sheet of stage B (`litSheet()`). And: every name the app passes to
`icon('…')` has its file, and every file is called somewhere."""
import re
import pytest
from conftest import ROOT, SIGN, open_page
from test_games import SETUP, REDRAWN

UI_DIR = ROOT / 'design' / 'icons' / 'ui'
FILES = sorted(f.stem for f in UI_DIR.glob('*.svg'))
SIGNS = {'next': '▶', 'again': '↻', 'close': '✕'}

# each place: how to open it, its buttons (selector → sign), and its own text that is not a sign (✓, ❓)
DUEL = "()=>{go('duel',{})}"
PLACES = {
    'memory won': ("""()=>{go('memory',{});ctx.cards.forEach(c=>ctx.matched.add(c.id));ctx.wonAt=Date.now()-5000;render()}""",
                   [('#app .mwon .go.alt', '↻'), ('#app .mwon .go:not(.alt)', '▶')]),
    'two players': (DUEL, [('#app .dmid button:nth-child(1)', '✕')]),
    'two players won': ("()=>{go('duel',{});ctx.score=[5,2];render()}",
                        [('#app .dmid button:nth-child(1)', '✕'), ('#app .dmid button:nth-child(2)', '↻')]),
    'writing board': ("""()=>{startSession({id:null},[{t:'write',text:'a',lvl:1,noDemo:true},{t:'meet',it:I('ani_dog')}]);
                         document.querySelector('#exb .wnext').style.display='block'}""", [('#exb .wnext', '▶')]),
    'dialogue end': ("()=>{const u=PATH.find(u=>u.kind==='D');go('dlg',{u,n:u.ids.length})}", [('#app button.go', '✓ ▶')]),
    'story end': ("()=>{go('story',{u:PATH.find(u=>u.kind==='ST'),tr:false})}", [('#app button.go', '❓ ▶')]),
    'reading check end': ("""()=>{const p=P();p.checks=[{at:Date.now(),r:{letters:{ok:12,n:20},words:{ok:3,n:8},sentences:{ok:2,n:5},writing:{ok:1,n:4}}}];
                             save();go('chkres',{pid:p.id})}""", [('#app > button.go', '▶')]),
    'dialogue top': ("()=>{const u=PATH.find(u=>u.kind==='D');go('dlg',{u,n:1})}", [('#app > button.x.xtop', '✕')]),
    'story top': ("()=>{go('story',{u:PATH.find(u=>u.kind==='ST'),tr:false})}", [('#app > button.x.xtop', '✕')]),
    'memory locked': ("()=>{const p=P(),k=p.prog;p.prog={};go('memory',{});p.prog=k}", [('#app .card .go.alt', '✕')]),   # no word known: 🔒
    'letters sheet': ("()=>{closeModal();go('home',{});litSheet()}", [('#modal .sendb button', '✕')]),
}


def test_every_icon_name_has_its_file_and_every_file_is_called():
    """Review of #281, note 1: a name with a typo (`icon('nxet', '▶')`) shows the emoji without a word, and a file nobody
    calls is embedded for nothing. The names are read from the app's source."""
    called = set()
    for f in sorted((ROOT / 'src').glob('*.js')):
        src = f.read_text(encoding='utf-8')
        called |= set(re.findall(r"\bicon\(\s*['\"`]([^'\"`]+)['\"`]", src))
        # icon() with something other than a written name could not be checked here: keep the names literal
        assert not re.findall(r"\bicon\(\s*[^'\"`\s)]", src), f.name
    missing = sorted(called - set(FILES))
    assert not missing, 'icon() names without design/icons/ui/<name>.svg: %s' % missing
    unused = sorted(set(FILES) - called)
    assert not unused, 'files in design/icons/ui/ that no icon() calls: %s' % unused


@pytest.mark.parametrize('place', list(PLACES))
def test_the_last_glyphs_are_icons(page, place):
    """Each button holds the icon of its sign (role img, the sign as its aria-label) and no glyph in its text; with the
    icons read back as their labels (SIGN) it shows what it showed before. Class, onclick and aria-label stay."""
    page.evaluate(SETUP, ['A', [], 'A'])
    page.evaluate(REDRAWN)          # #305: the app's second draw (0.8 s after its start) must be over before a place opens
    if 'two players' in place:
        page.evaluate("()=>{S.set.entts=true}")            # the duel is played by ear: a voice (conftest fakes one)
    js, buttons = PLACES[place]
    page.evaluate(js); page.wait_for_timeout(200)
    for sel, sign in buttons:
        b = page.locator(sel)
        assert b.count() == 1, (place, sel)
        assert b.evaluate(SIGN) == sign, (place, sel, b.evaluate(SIGN))
        icons = b.locator('.ico')
        names = [n for n, s in SIGNS.items() if s in sign]
        assert icons.count() == len(names) == 1, (place, sel)
        assert icons.get_attribute('role') == 'img' and icons.get_attribute('aria-label') == SIGNS[names[0]], (place, sel)
        assert icons.locator('svg[aria-hidden="true"]').count() == 1, (place, sel)
        text = b.inner_text()
        assert not any(g in text for g in '▶↻✕'), (place, sel, text)
        assert text.strip() == sign.replace(SIGNS[names[0]], '').strip(), (place, sel, text)   # ✓ and ❓ stay text
    assert page.errors == [], page.errors


def test_a_second_draw_would_take_the_locked_memory_screen_away(page):
    """#305: why the two tests around this one wait for the app's second draw. The place “memory locked” empties the
    progress only while the game opens; any later draw shows the real game, without 🔒 and its ✕ (the test then failed
    with a timeout, about once in a whole run of the suite)."""
    page.evaluate(SETUP, ['A', [], 'A']); page.evaluate(REDRAWN)
    page.evaluate(PLACES['memory locked'][0]); page.wait_for_timeout(1000)      # longer than the 0.8 s: no draw comes any more
    assert page.locator('#app .card .go.alt .ico').count() == 1
    page.evaluate("()=>render()")
    assert page.locator('#app .card .go.alt').count() == 0


def test_the_locked_two_player_game_has_the_close_icon(page):
    """Fewer than four known words: the two-player screen shows 🔒 and only ✕ in its middle bar."""
    page.evaluate(SETUP, ['A', [], 'none']); page.evaluate(DUEL); page.wait_for_timeout(100)
    b = page.locator('#app .dmid button')
    assert b.count() == 1 and b.evaluate(SIGN) == '✕' and b.locator('.ico[aria-label="✕"]').count() == 1
    assert '✕' not in b.inner_text()
    b.click(); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'games'


SIZES = [(360, 560), (360, 616), (320, 568)]


@pytest.mark.parametrize('w,h', SIZES, ids=lambda s: str(s))
def test_the_icons_sit_in_their_buttons_like_the_emoji(browser, app_url, w, h):
    """At the reviewer's window sizes: each icon is the size of the emoji it replaces (1.15em of its button), in the
    button's colour, inside the button and across in its middle (the text sign beside it: the pair in the middle); ↻ and ▶
    of the memory game stand side by side at one height; the two-player middle bar is no higher than with the emoji, and
    ✓ ▶ / ❓ ▶ stay on one line."""
    c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
    BOX = """(sel)=>{const b=document.querySelector(sel),r=b.getBoundingClientRect(),i=b.querySelector('.ico').getBoundingClientRect(),
      cs=getComputedStyle(b),g=document.createRange();g.selectNodeContents(b);const t=g.getClientRects();
      const lines=new Set([...t].filter(x=>x.height>0).map(x=>Math.round(x.top+x.height/2)));
      return {r:{l:r.left,t:r.top,w:r.width,h:r.height},i:{l:i.left,r:i.right,t:i.top,b:i.bottom,w:i.width,h:i.height},
        fs:parseFloat(cs.fontSize),pl:parseFloat(cs.paddingLeft),pr:parseFloat(cs.paddingRight),
        col:getComputedStyle(b.querySelector('.ico')).color,txt:cs.color,cw:b.scrollWidth<=b.clientWidth+1}}"""
    try:
        pg.evaluate(SETUP, ['A', [], 'A']); pg.evaluate("()=>{S.set.entts=true}")
        pg.evaluate(REDRAWN)        # #305, as above
        for place, (js, buttons) in PLACES.items():
            pg.evaluate(js); pg.wait_for_timeout(200)
            boxes = []
            for sel, sign in buttons:
                b = pg.evaluate(BOX, sel); boxes.append(b); i, r = b['i'], b['r']
                assert abs(i['w'] - 1.15 * b['fs']) < 1 and abs(i['h'] - 1.15 * b['fs']) < 1, (w, h, place, sel, b)
                assert b['col'] == b['txt'], (w, h, place, sel, b)
                assert r['l'] <= i['l'] and i['r'] <= r['l'] + r['w'] and r['t'] <= i['t'] and i['b'] <= r['t'] + r['h'], (w, h, place, sel, b)
                assert b['cw'], (w, h, place, sel, b)                                        # nothing cut
                if len(sign) == 1:                                                            # the icon alone: across in the middle
                    mid = r['l'] + b['pl'] + (r['w'] - b['pl'] - b['pr']) / 2
                    assert abs((i['l'] + i['r']) / 2 - mid) < 1.5, (w, h, place, sel, b)
            if place == 'memory won':
                a, n = boxes
                assert abs(a['r']['t'] - n['r']['t']) < .5 and abs(a['r']['h'] - n['r']['h']) < .5, (w, h, a, n)
                assert abs(a['i']['t'] - n['i']['t']) < .5 and a['r']['l'] + a['r']['w'] <= n['r']['l'], (w, h, a, n)
            if place == 'two players won':
                assert abs(boxes[0]['r']['h'] - boxes[1]['r']['h']) < .5 and abs(boxes[0]['i']['t'] - boxes[1]['i']['t']) < .5, (w, h, boxes)
            if place in ('dialogue end', 'story end'):
                one = pg.evaluate("""()=>{const b=document.querySelector('#app button.go'),i=b.querySelector('.ico').getBoundingClientRect(),
                  g=document.createRange();g.setStart(b.firstChild,0);g.setEnd(b.firstChild,1);const t=g.getBoundingClientRect();
                  return Math.abs((t.top+t.bottom)/2-(i.top+i.bottom)/2) < t.height/2 && t.right <= i.left}""")
                assert one, (w, h, place)                                                     # ✓ / ❓ and ▶ on one line
        pg.evaluate("()=>closeModal()")                                                      # the letters sheet, the last place
        # the middle bar of the duel: as high as with the emoji ✕ (and ↻)
        for js in (DUEL, "()=>{go('duel',{});ctx.score=[5,2];render()}"):
            pg.evaluate(js); pg.wait_for_timeout(100)
            ico = pg.evaluate("()=>document.querySelector('#app .dmid').getBoundingClientRect().height")
            pg.evaluate("()=>{window._UI={...UI};delete UI.close;delete UI.again;render()}"); pg.wait_for_timeout(100)
            emoji = pg.evaluate("()=>document.querySelector('#app .dmid').getBoundingClientRect().height")
            pg.evaluate("()=>{Object.assign(UI,window._UI)}")
            assert ico <= emoji + .5, (w, h, js, ico, emoji)
        assert pg.errors == [], pg.errors
    finally:
        c.close()
