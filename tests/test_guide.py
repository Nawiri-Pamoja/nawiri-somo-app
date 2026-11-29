"""The helper guide (HELPERS.md) is built into the app and opens without internet."""
def test_guide_is_inside_the_app(page):
    page.evaluate("()=>{helper=true;go('helper')}"); page.click('text=📖 The full guide for helpers')
    t = page.inner_text('#app')
    assert 'Check the Dholuo' in t and 'Super-helpers' in t and '**' not in t and '##' not in t
    assert page.evaluate("()=>document.querySelectorAll('.guide h3').length") >= 7
