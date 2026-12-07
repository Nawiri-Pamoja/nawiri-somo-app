"""The helper's name field says a nickname is fine (coordination, 6 Dec 2026).

The name a helper types goes into the thank-you list and, with what they send, into the project's public files.
Helpers are often children, so both name fields and HELPERS.md say that a nickname is fine.
"""
from pathlib import Path
from conftest import open_page


def test_name_fields_offer_a_nickname(browser, app_url):
    ctx, pg = open_page(browser, app_url)
    pg.evaluate("()=>{S.helper={name:'',ok:false};save();helper=true;go('helper')}"); pg.wait_for_timeout(300)
    ph = pg.evaluate("()=>[...document.querySelectorAll('#app input')].map(i=>i.placeholder)")
    assert any('nickname' in p for p in ph), ph            # Helpers page, "Your name and agreement"
    pg.evaluate("()=>{CONFIG.sendUrl='https://example.invalid';sendAll()}"); pg.wait_for_timeout(300)
    assert 'nickname' in pg.get_attribute('#aname', 'placeholder')   # the agreement sheet before the first send
    ctx.close()


def test_helpers_guide_says_children_use_a_nickname():
    guide = (Path(__file__).resolve().parent.parent / 'HELPERS.md').read_text(encoding='utf-8')
    assert 'children should always use a nickname' in guide
