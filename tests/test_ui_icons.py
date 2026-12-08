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
                '<use href="#c"/>', '<rect fill="url(#g)" width="4" height="4"/>', '<foreignObject></foreignObject>']:
        assert ui_icons.clean(SVG.replace('</svg>', bad + '</svg>')) is None, bad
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
