"""Issue #58, step 4: control icons. build.py embeds design/icons/ui/<name>.svg inline (tools/ui_icons.py → UI), and
icon('name', '⚙️') shows the icon, or the emoji as before while there is no icon for that job."""
import os, sys, pathlib
from conftest import ROOT

sys.path.insert(0, str(ROOT / 'tools'))
import ui_icons

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48"><circle cx="24" cy="24" r="18" fill="none" stroke="currentColor" stroke-width="4"/></svg>'
KID = """()=>{S.profiles=[{id:'p1',av:'🦒',name:'Achieng',dir:'en',start:'A',seeds:5,stars:{},prog:{}}];S.cur='p1';save();helper=false;pickP('p1')}"""


def test_only_plain_drawings_are_embedded(tmp_path):
    ok = ui_icons.clean('<?xml version="1.0"?>\n<!-- a comment -->\n' + SVG.replace('><', '>\n  <'))
    assert ok.startswith('<svg aria-hidden="true" focusable="false" ') and ok.endswith('</svg>')
    assert 'width="48"' not in ok and '\n' not in ok and 'comment' not in ok and 'stroke-width="4"' in ok
    for bad in ['<script>alert(1)</script>', '<style>circle{fill:red}</style>', '<text x="1">A</text>',
                '<rect onclick="x()" width="4" height="4"/>', '<a href="https://example.org"><rect/></a>',
                '<use href="#c"/>', '<rect fill="url(#g)" width="4" height="4"/>', '<foreignObject></foreignObject>',
                # review of #58: the filter was a deny list. HTML inside an inline <svg> is moved out of it by the parser,
                # and an <img> there was a real request to another server. Only drawing elements pass now.
                '<img src="https://example.invalid/x.png">', '<IMG SRC=x>', '<embed src="x">', '<object data="x"></object>',
                '<video src="x" autoplay></video>', '<meta http-equiv="refresh" content="0;url=https://example.invalid">',
                '<form></form>', '<div style="position:fixed">x</div>', '<p>x</p>', '<image/>', '<animate attributeName="r"/>',
                '<rect style="fill:red" width="4" height="4"/>', '<![CDATA[x]]>']:
        assert ui_icons.clean(SVG.replace('</svg>', bad + '</svg>')) is None, bad
    for good in ['<g fill="none" stroke-linecap="round"><path d="M4 4L8 8" opacity="0.2"/><polyline points="1 2 3 4"/></g>',
                 '<title>next</title><defs/><rect width="4" height="4" rx="1"/><ellipse rx="2" ry="1"/><line x1="1" y1="2" x2="3" y2="4"/><polygon points="1 2 3 4 5 6"/>']:
        assert ui_icons.clean(SVG.replace('</svg>', good + '</svg>')), good                 # fill-based and line-based sets pass
    assert ui_icons.clean('<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/></svg>') is None     # no viewBox
    for name, text in [('settings.svg', SVG), ('Bad Name.svg', SVG), ('evil.svg', SVG.replace('<circle', '<circle onload="x()"')),
                       ('readme.txt', 'not an icon')]:
        (tmp_path / name).write_text(text, encoding='utf-8')
    assert list(ui_icons.load(str(tmp_path))) == ['settings']
    assert ui_icons.load(str(tmp_path / 'missing')) == {}


def test_every_icon_in_the_repo_is_embedded():
    """A file in design/icons/ui/ that build.py would skip must not get in unnoticed."""
    d = ROOT / 'design' / 'icons' / 'ui'
    files = sorted(f.name[:-4] for f in d.glob('*.svg')) if d.is_dir() else []
    assert sorted(ui_icons.load(str(d))) == files


def test_emoji_stay_until_there_is_an_icon(page):
    page.evaluate(KID); page.wait_for_timeout(100)
    if page.evaluate("()=>Object.keys(UI).length") == 0:          # no icon yet: everything as before
        assert '⚙️' in page.inner_text('#hstat .hgear') and page.locator('.ico').count() == 0
        assert page.inner_text('#nav').count('🛤️') == 1
    assert page.evaluate("()=>[icon('nothing-yet', '🔁'), icon('nothing-yet', '▶')]") == ['🔁', '▶']


def test_an_icon_replaces_its_emoji_where_it_is_used(page):
    page.evaluate(KID)
    page.evaluate("(s)=>{for (const n of ['settings','path','games','words','close','next','listen','edit']) UI[n]=s; render()}",
                  ui_icons.clean(SVG))
    # header ⚙ and the bottom bar: the icon, the emoji only as the label for screen readers
    g = page.locator('#hstat .hgear .ico')
    assert g.count() == 1 and g.get_attribute('role') == 'img' and g.get_attribute('aria-label') == '⚙️'
    assert '⚙' not in page.inner_text('#hstat .hgear') and page.locator('#hstat .hgear svg[aria-hidden="true"]').count() == 1
    assert page.locator('#nav button .ico').count() == 3 and not any(e in page.inner_text('#nav') for e in '🛤🎲📖')
    assert page.locator('#nav button img.emo').count() == 1                                # "Me" keeps the child's animal
    box = page.locator('#hstat .hgear .ico').bounding_box(); fs = page.evaluate("()=>parseFloat(getComputedStyle(document.querySelector('.hgear')).fontSize)")
    assert abs(box['width'] - 1.15 * fs) < 1.5 and abs(box['height'] - 1.15 * fs) < 1.5   # the size of the emoji it replaces
    page.click('#hstat .hgear'); page.wait_for_timeout(200); assert page.locator('#amenu').count() == 1   # still a working button
    page.evaluate("()=>{adultClose();openUnit(PATH[0].id)}"); page.wait_for_timeout(300)
    # lesson frame: ✕, ✎ Jokony, ▶, 🔊
    assert page.locator('.sxtop .x .ico').count() == 1 and '✕' not in page.inner_text('.sxtop .x')
    assert page.evaluate("()=>document.querySelector('.sxtop .km').textContent.trim()") == 'Jokony' and page.locator('.sxtop .km .ico').count() == 1
    assert page.locator('#app .ico[aria-label="🔊"], #app .ico[aria-label="▶"]').count() >= 1
    assert '🔊' not in page.inner_text('#app') and '▶' not in page.inner_text('#app')
    page.click('.sxtop .x'); page.wait_for_timeout(300)
    assert page.evaluate("()=>view") == 'home'


def test_icons_in_the_bottom_bar_are_centred_and_clear_of_the_label(browser, app_url):
    """Review of #58: `#nav span` also matched the icon's own <span class="ico">, which became a block at the left edge
    of its tab, and the label was drawn over it. The bar is on every child screen."""
    from conftest import open_page
    for w, h in ((360, 560), (320, 568)):
        c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
        try:
            pg.evaluate(KID)
            emoji = pg.evaluate("()=>[...document.querySelectorAll('#nav button')].map(b=>b.getBoundingClientRect().height)")
            pg.evaluate("(s)=>{for (const n of ['path','games','words']) UI[n]=s; render()}", ui_icons.clean(SVG))
            r = pg.evaluate("""()=>[...document.querySelectorAll('#nav button')].slice(0,3).map(b=>{const t=b.getBoundingClientRect(),i=b.querySelector('.ico').getBoundingClientRect(),
              g=document.createRange();g.selectNodeContents(b.lastChild.nodeType===3?b.lastChild:b.querySelector('small'));const l=g.getBoundingClientRect();
              const f=document.createRange();f.setStartAfter(b.querySelector('span'));f.setEndAfter(b.lastChild);const lab=f.getBoundingClientRect();
              return {off:(i.left+i.right)/2-(t.left+t.right)/2,gap:lab.top-i.bottom,w:i.width,h:t.height}})""")
            assert len(r) == 3
            for x in r:
                assert abs(x['off']) < 1.5, (w, x)                 # in the middle of its tab (was 20 to 25 px to the left)
                assert x['gap'] >= -1, (w, x)                      # the label starts under the icon (was drawn over it)
                assert 28 <= x['w'] <= 36, (w, x)                  # the size of the emoji it replaces
            assert [x['h'] for x in r] == emoji[:3], (w, r, emoji)  # the bar is as high as with the emoji: nothing above it moves
            assert pg.errors == [], pg.errors
        finally:
            c.close()



def test_the_go_on_button_keeps_its_size_with_its_icon(browser, app_url):
    """#275: the big go-on button (`nextBtn()`, the first screen of the first lesson) and ▶ of the result screen hold the
    icon `next` (design/icons/ui/next.svg; without the file a test drawing) in the place of the emoji: the same box as with
    the emoji, the icon in its middle, white like the emoji's text, the size of the emoji (1.15em). The ▶ stays its
    aria-label. Passes with and without the file in the repo."""
    from conftest import open_page, SIGN
    svg = ui_icons.load(str(ROOT / 'design' / 'icons' / 'ui')).get('next') or ui_icons.clean(SVG)
    BOX = """(sel)=>{const b=document.querySelector(sel),r=b.getBoundingClientRect(),i=b.querySelector('.ico');
      const k=i&&i.getBoundingClientRect(),fs=parseFloat(getComputedStyle(b).fontSize);
      return {l:r.left,t:r.top,w:r.width,h:r.height,fs, ico:k&&{dx:(k.left+k.right)/2-(r.left+r.right)/2,dy:(k.top+k.bottom)/2-(r.top+r.bottom)/2,
        w:k.width,h:k.height,col:getComputedStyle(i).color,txt:getComputedStyle(b).color,svg:!!i.querySelector('svg[aria-hidden="true"]')}}}"""
    for w, h in ((360, 560), (360, 616), (320, 568)):
        c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True)
        try:
            pg.evaluate(KID); pg.evaluate("()=>{window.NEXT=UI.next;delete UI.next;openUnit(PATH[0].id)}"); pg.wait_for_timeout(300)
            for screen, sel in (('lesson', '#app button.go'), ('result', '#app .rbtn .go:not(.alt)')):
                if screen == 'result':
                    pg.evaluate("()=>{delete UI.next;finishSession()}"); pg.wait_for_timeout(200)
                pg.evaluate("()=>{delete UI.next;render()}"); pg.wait_for_timeout(100)
                assert pg.locator(sel).count() == 1, (w, h, screen)
                emoji = pg.evaluate(BOX, sel)
                assert emoji['ico'] is None and pg.locator(sel).evaluate(SIGN) == '▶', (w, h, screen)
                pg.evaluate("(s)=>{UI.next=s;render()}", svg); pg.wait_for_timeout(100)
                b = pg.evaluate(BOX, sel); i = b['ico']
                assert i and i['svg'] and pg.locator(sel).evaluate(SIGN) == '▶', (w, h, screen, b)
                assert pg.locator(sel + ' .ico').get_attribute('role') == 'img' and pg.locator(sel + ' .ico').get_attribute('aria-label') == '▶'
                assert '▶' not in pg.inner_text(sel), (w, h, screen)
                for k in ('l', 't', 'w', 'h'):
                    assert abs(b[k] - emoji[k]) < .5, (w, h, screen, k, b, emoji)     # the same size and place as with ▶
                # in the middle of the button: across to 1 px; down 2.25 px below the middle of a 68 px button, from the
                # shared `.ico` rule (vertical-align: -.2em), as every control icon: on the result screen exactly as ↻
                assert abs(i['dx']) < 1 and abs(i['dy']) < 3, (w, h, screen, i)
                if screen == 'result':
                    assert abs(i['dy'] - pg.evaluate(BOX, '#app .rbtn .go.alt')['ico']['dy']) < .1, (w, h, i)
                assert abs(i['w'] - 1.15 * b['fs']) < 1 and abs(i['h'] - 1.15 * b['fs']) < 1, (w, h, screen, i)
                assert i['col'] == i['txt'] == 'rgb(255, 255, 255)', (w, h, screen, i)   # white on the orange button
            pg.evaluate("()=>{UI.next=window.NEXT;if(!UI.next)delete UI.next}")
            assert pg.errors == [], pg.errors
        finally:
            c.close()


def test_the_placeholder_of_the_go_on_button_holds_what_the_button_holds(page):
    """#275, from the review: before a wrong tap a hidden placeholder keeps the place of ▶ (#31: nothing moves). It must
    hold the same content as the button that replaces it (the icon, or the emoji without a file), so both are equally
    high on every device; with the glyph in the placeholder and the icon in the button that held only by luck of the font."""
    from test_instructions import KID
    page.evaluate(KID, 'en')
    page.evaluate("""()=>{const pool=['ani_goat','ani_cow','ani_chicken','ani_fish'].map(I);
      startSession({id:null,en:'Test'}, [pk(pool[0],'a>p',pool,3), {t:'meet', it:I('ani_cat')}])}""")
    page.wait_for_selector('#app .go.ghost', state='attached')
    ghost = page.evaluate("()=>{const g=document.querySelector('#app .go.ghost'), r=g.getBoundingClientRect(); return {html:g.innerHTML, h:r.height, top:r.top}}")
    page.evaluate("()=>X.pick(pickSt(cur()).opts.findIndex(o=>o.id!=='ani_goat'))")
    page.wait_for_selector('#app button.go')
    btn = page.evaluate("()=>{const g=document.querySelector('#app button.go'), r=g.getBoundingClientRect(); return {html:g.innerHTML, h:r.height, top:r.top}}")
    assert ghost['html'] and ghost == btn, (ghost, btn)
