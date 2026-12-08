"""#178: the toast stands at the top under the header and never takes a tap. At the bottom (100 px above the edge) it lay
   over the next entry of the recorder after every "✓ Keep" (1,738 times), over "📤 Send now" at the end of a block, and
   over the buttons of the next item in the review list after 🚩 – a tap on "✓ Done" under it did nothing."""
from conftest import open_page
from test_recorder_main import opened, main
from test_review_protect import SUP, ITEMS

TOAST = "()=>{const t=$('toast'),r=t.getBoundingClientRect();return t.style.display==='block'&&[r.left,r.top,r.right,r.bottom]}"
BOXES = """s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect();
  return [e.textContent.trim().slice(0,30),[r.left,r.top,r.right,r.bottom]]})"""
# for every visible button of the screen: is it what a tap at its centre reaches? (only buttons inside the window and not
# under the header or the bottom bar, which cover a scrolled page on purpose)
REACHED = """s=>{const top=document.querySelector('header').getBoundingClientRect().bottom, nav=$('nav'),
  low=nav&&nav.offsetParent?nav.getBoundingClientRect().top:innerHeight;
  return [...document.querySelectorAll(s)].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
    if(y<=top||y>=low) return null; const e=document.elementFromPoint(x,y); return [b.textContent.trim().slice(0,30), !!e&&(e===b||b.contains(e))]}).filter(Boolean)}"""
PEND = """()=>{rec={id:ctx.list[ctx.i].id,lang:'luo',state:'pending',blob:new Blob(['x'],{type:'audio/webm'}),fromQueue:true,discard:false,
  timer:null,at:0,mr:{state:'inactive',stop(){}},stream:{getTracks:()=>[]}};render()}"""

def overlap(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

def inside(pg, box):
    w, h = pg.evaluate("()=>[innerWidth,innerHeight]")
    assert box[0] >= 0 and box[1] >= 0 and box[2] <= w and box[3] <= h, (box, w, h)


def test_the_toast_after_keep_leaves_the_next_entry_free(browser, app_url):
    for w, h in [(360, 740), (960, 600)]:
        c, pg = opened(browser, app_url, w, h)
        try:
            pg.evaluate(PEND); assert main(pg)[0] == '✓ Keep'
            pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)          # a real tap on "✓ Keep"
            assert pg.evaluate("()=>[haveLocal.has('syl_a|luo'), ctx.list[ctx.i].id, $('toast').textContent]") == [True, 'syl_e', 'Saved 🎙️ ✓']
            t = pg.evaluate(TOAST); assert t, 'no toast'
            inside(pg, t)
            under = pg.evaluate(BOXES, '#app .card .tt, #app .card .nt, #app .card .pic, #app .recmain button, #app .recsub button, #app .recnav button, #app .revtop button')
            assert any(n == '● Record' for n, _ in under)
            hit = [(n, b) for n, b in under if overlap(t, b)]
            assert hit == [], ((w, h), t, hit)
            assert all(ok for _, ok in pg.evaluate(REACHED, '#app button')), pg.evaluate(REACHED, '#app button')
            assert pg.errors == [], pg.errors
        finally: c.close()


def test_the_toast_at_the_end_of_a_block_leaves_send_now_free(browser, app_url):
    c, pg = opened(browser, app_url, 360, 740)
    try:
        pg.evaluate("()=>{CONFIG.sendUrl=CONFIG.sendUrl||'https://example.invalid/send';const k=ctx.list[ctx.i].id;KIND.syl.forEach(i=>i.id!==k&&haveLocal.add(i.id+'|luo'));go('recorder',{lang:'luo',sc:'plan',blk:0})}"); pg.wait_for_timeout(300)
        assert pg.evaluate("()=>ctx.list.length-ctx.i") == 1                                 # one entry left in the block
        pg.evaluate(PEND); pg.locator('#app .recmain button').click(); pg.wait_for_timeout(300)   # "✓ Keep" on the block's last entry
        assert 'Block done' in pg.inner_text('#app') and pg.evaluate("()=>$('toast').textContent") == 'Saved 🎙️ ✓'
        t = pg.evaluate(TOAST); assert t, 'no toast'
        inside(pg, t)
        under = pg.evaluate(BOXES, '#app .pdone .tt, #app .pdone .punsent, #app .pdone button, #app .pgo, #app .recnav button, #app .revtop button')
        assert any(n == '📤 Send now' for n, _ in under), under
        assert [(n, b) for n, b in under if overlap(t, b)] == []
        assert all(ok for _, ok in pg.evaluate(REACHED, '#app button'))
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_a_tap_under_the_flag_toast_reaches_the_next_item(browser, app_url):
    c, pg = open_page(browser, app_url, viewport={'width': 360, 'height': 740})
    try:
        pg.evaluate(SUP, ['luo'])
        its = pg.evaluate(ITEMS)
        pg.evaluate("(q)=>{REVQ=q;go('rev',{})}", [its[1], its[0]]); pg.wait_for_timeout(200)   # an edit, then a note
        assert pg.evaluate("()=>openItems()[0].kind") == 'edit'
        pg.click('text=🚩 Not OK – to the admin'); pg.wait_for_timeout(100)
        assert pg.evaluate("()=>$('toast').textContent").startswith('🚩 Goes to the admin')
        t = pg.evaluate(TOAST); assert t, 'no toast'
        inside(pg, t)
        reached = pg.evaluate(REACHED, '#app button')
        assert any(n == '✓ Done' for n, _ in reached) and all(ok for _, ok in reached), reached
        assert pg.evaluate(TOAST)                                                            # still shown
        b = pg.locator('#app button', has_text='✓ Done').bounding_box()
        pg.mouse.click(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); pg.wait_for_timeout(100)   # a tap where the toast may lie
        assert pg.evaluate("()=>S.rev.ans.aaaaaaaaaaa1&&S.rev.ans.aaaaaaaaaaa1.a") == 'ok'      # ✓ Done
        assert pg.errors == [], pg.errors
    finally: c.close()


def test_in_a_lesson_the_toast_is_on_the_screen_and_the_close_button_takes_a_tap(browser, app_url):
    for w, h in [(360, 740), (320, 568)]:
        c, pg = open_page(browser, app_url, viewport={'width': w, 'height': h})
        try:
            pg.evaluate("()=>{ctx={av:'🦁'};mkP('en','A');startSession(PATH[0],[pk(I('ani_dog'),'a>p',null,4)])}"); pg.wait_for_timeout(200)
            assert pg.evaluate("()=>!!ses")
            pg.evaluate("()=>toast('🚩 Goes to the admin with your next “Send”')")            # the longest line: several lines at 320 px
            t = pg.evaluate(TOAST); assert t, 'no toast'
            inside(pg, t)
            assert all(ok for _, ok in pg.evaluate(REACHED, '#app button'))
            b = pg.locator('#app .sxtop .x').bounding_box()
            assert pg.evaluate("([x,y])=>{const e=document.elementFromPoint(x,y);return !!e.closest('.sxtop .x')}", [b['x'] + b['width'] / 2, b['y'] + b['height'] / 2])
            pg.mouse.click(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); pg.wait_for_timeout(200)
            assert pg.evaluate("()=>[ses, view]") == [None, 'home']
            assert pg.errors == [], pg.errors
        finally: c.close()


def test_the_toast_never_takes_a_tap(page):
    page.evaluate("()=>toast('x')")
    assert page.evaluate("()=>getComputedStyle($('toast')).pointerEvents") == 'none'
