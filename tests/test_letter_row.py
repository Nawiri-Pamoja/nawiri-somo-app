"""Issue #201: stage B shows its progress without digits, as a row of the 27 letters (LIT_SEQ, handwriting font) between
the stage's heading and the path. A letter is learnt when its letter lesson is passed (coloured like a finished node),
the others are pale and do nothing. A tap on a learnt letter says its sound; the row never opens a lesson. Only on
stage B; it fits small screens and the next lesson is still scrolled into view."""
import pytest
from conftest import open_page

ROW = """()=>{const r=document.querySelector('.lrow'); if(!r) return null;
  return {label:r.getAttribute('aria-label'), cells:[...r.querySelectorAll('.lc')].map(c=>({t:c.textContent, ok:c.classList.contains('ok'),
    btn:c.tagName==='BUTTON', lab:c.getAttribute('aria-label'), tab:c.tabIndex, hand:!!c.querySelector('.hand')}))}}"""
SPY = """()=>{window.LOG=[]; window.Audio=function(u){this.src=u; this.play=()=>{LOG.push('play'); return Promise.resolve()}; this.pause=()=>{}};
  const ab=audioBlob; window.audioBlob=async(id,l)=>{LOG.push(id+'|'+l); return ab(id,l)}; window.tts=async(t,l)=>{LOG.push('tts:'+t); return true}}"""
REC = """async(k)=>{await DB.put(k,{blob:new Blob(['x'],{type:'audio/webm'}),mime:'audio/webm',ts:Date.now(),by:'Test'}); haveLocal.add(k)}"""


def make(page, d='en', start='A'):
    page.evaluate("([d,s])=>{S.set.openAll=false;S.set.sw=false;ctx={av:'🦁',name:'Ann'};mkP(d,s)}", [d, start])


def lesson(page, l):
    return page.evaluate("l=>PATH.find(u=>u.kind==='LT'&&u.l===l).id", l)


def test_new_child_sees_27_pale_letters_in_order(page):
    make(page)
    assert page.evaluate(ROW) is None                       # stage A is shown first: no row
    page.evaluate("go('home',{stage:'B'})")
    r = page.evaluate(ROW)
    assert r['label'] == 'Letters learnt'
    assert [c['t'] for c in r['cells']] == page.evaluate("LIT_SEQ")
    assert len(r['cells']) == 27 and all(c['hand'] for c in r['cells'])
    assert not any(c['ok'] or c['btn'] or c['tab'] >= 0 for c in r['cells'])     # pale: not a button, not focusable
    # between the heading and the path, no digits
    assert page.evaluate("()=>{const r=document.querySelector('.lrow');return r.previousElementSibling.classList.contains('sthead')&&r.nextElementSibling.classList.contains('path')}")
    assert not any(ch.isdigit() for ch in page.inner_text('.lrow'))


def test_learnt_means_the_letter_lesson_is_passed(page):
    make(page)
    page.evaluate("([a,m,o])=>{const p=P();p.stars[a]=3;p.stars[m]=2;p.stars[o]=1;save()}", [lesson(page, x) for x in 'amo'])
    page.evaluate("go('home',{stage:'B'})")
    r = page.evaluate(ROW)
    assert [c['t'] for c in r['cells'] if c['ok']] == ['a', 'm']            # 1 star: not passed yet
    assert all(c['btn'] and c['lab'] == c['t'] for c in r['cells'] if c['ok'])
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, "ng'"))
    page.evaluate("go('home',{stage:'B'})")
    assert [c['t'] for c in page.evaluate(ROW)['cells'] if c['ok']] == ['a', 'm', "ng'"]


def test_no_row_on_other_stages_or_without_stage_b(page):
    make(page)
    page.evaluate("()=>{S.set.openAll=true}")
    for s in ['A', 'B2', 'C', 'D', 'H']:
        page.evaluate("s=>go('home',{stage:s})", s)
        assert page.evaluate("document.querySelector('.stages .on').dataset.st") == s
        assert page.locator('.lrow').count() == 0, s
    for d, start in [('en', 'C'), ('luo', 'C')]:            # Anyalo somo and learners of Dholuo have no stage B
        make(page, d, start)
        for s in page.evaluate("stagesFor(P()).map(s=>s.id)"):
            page.evaluate("s=>go('home',{stage:s})", s)
            assert page.locator('.lrow').count() == 0, (d, s)


def test_tap_on_a_learnt_letter_says_its_sound_pale_does_nothing(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'm'))
    page.evaluate(SPY)
    page.evaluate(REC, 'syl_ma|luo'); page.evaluate(REC, 'syl_ta|luo')
    page.evaluate("go('home',{stage:'B'})")
    page.click('.lrow .lc.ok'); page.wait_for_timeout(300)
    assert page.evaluate("()=>LOG") == ['syl_ma|luo', 'play']
    assert page.evaluate("()=>[view, ctx.stage]") == ['home', 'B']
    page.evaluate("()=>{LOG.length=0}")
    page.locator('.lrow .lc', has_text='t').first.click(); page.wait_for_timeout(300)   # t is pale: nothing
    assert page.evaluate("()=>LOG") == [] and page.evaluate("view") == 'home'
    assert page.locator('.lrow button').count() == 1


def test_no_recording_no_sound(page):
    make(page)
    page.evaluate("i=>{P().stars[i]=3}", lesson(page, 'a'))
    page.evaluate(SPY)
    page.evaluate("go('home',{stage:'B'})")
    page.click('.lrow .lc.ok'); page.wait_for_timeout(300)
    assert not any(x == 'play' or x.startswith('tts:') for x in page.evaluate("()=>LOG"))
    assert page.evaluate("view") == 'home'


@pytest.mark.parametrize('w,h', [(320, 568), (360, 560), (412, 860)])
def test_row_fits_and_next_lesson_stays_in_view(browser, app_url, w, h):
    c, page = open_page(browser, app_url, viewport={'width': w, 'height': h})
    try:
        make(page)
        # stage A done, some letters learnt: the frontier is in B, the home screen opens there
        page.evaluate("()=>{const p=P();PATH.filter(u=>u.stage==='A').forEach(u=>p.stars[u.id]=3);PATH.filter(u=>u.stage==='B').slice(0,12).forEach(u=>p.stars[u.id]=3);save()}")
        page.evaluate("go('home')"); page.wait_for_timeout(400)
        assert page.evaluate("document.querySelector('.stages .on').dataset.st") == 'B'
        m = page.evaluate("""()=>{const r=document.querySelector('.lrow').getBoundingClientRect(), cs=[...document.querySelectorAll('.lrow .lc')].map(c=>c.getBoundingClientRect());
          const n=document.getElementById('nownode').getBoundingClientRect();
          return {h:r.height, lines:new Set(cs.map(c=>Math.round(c.top))).size, minH:Math.min(...cs.map(c=>c.height)), right:Math.max(r.right,...cs.map(c=>c.right)),
            left:Math.min(r.left,...cs.map(c=>c.left)), sw:document.documentElement.scrollWidth, iw:innerWidth, ih:innerHeight, nt:n.top, nb:n.bottom,
            fs:Math.min(...[...document.querySelectorAll('.lrow .hand')].map(e=>parseFloat(getComputedStyle(e).fontSize)))}}""")
        assert m['lines'] <= 3 and m['h'] <= 120, m
        assert m['minH'] >= 32 and m['fs'] >= 20, m
        assert m['left'] >= 0 and m['right'] <= m['iw'] and m['sw'] <= m['iw'], m
        assert m['nt'] >= 0 and m['nb'] <= m['ih'], m
        assert page.errors == []
    finally:
        c.close()
