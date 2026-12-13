"""Android back button, feedback from inside a lesson, and the "to send" overview."""
import json

def start(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur=null;save();helper=false;go('who')}""")

def test_back_button_goes_back_instead_of_closing(page):
    start(page)
    page.evaluate("()=>pickP('p1')"); page.wait_for_timeout(200)
    assert page.evaluate("()=>view") == 'home'
    page.evaluate("()=>go('dict')"); page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>view") == 'home'
    page.evaluate("()=>openUnit(PATH[0].id)"); page.wait_for_timeout(300)
    assert page.evaluate("()=>view") == 'ses'
    page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, ses]") == ['home', None]                       # back leaves the lesson
    page.evaluate("()=>{helper=true;go('helper')}"); page.evaluate("()=>go('guide')"); page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>view") == 'helper'
    page.evaluate("()=>openEdit('ani_dog')"); page.wait_for_timeout(100); page.go_back(); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, !!$('modal')]") == ['helper', False]           # back closes a sheet first
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>[view, helper]") == ['home', False]     # where ⚙ was tapped (#72)
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'who'
    assert page.evaluate("()=>NAVTRAP") is False                                    # on the first screen back closes the app again
    assert page.errors == [], page.errors

def test_contribution_menu_in_a_lesson_and_the_outbox(page):
    start(page); page.evaluate("()=>{pickP('p1');S.helper.name='Teacher Mary';S.helper.ok=true;save()}")
    page.evaluate("()=>openUnit(PATH.find(u=>u.kind==='W').id)"); page.wait_for_timeout(300)
    assert page.locator('#exb .pen').count() == 0                                    # no pen in the exercise for children
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    assert '× ' in page.inner_text('#modal')                                         # children meet the sum first
    a, b = page.evaluate("()=>KMG"); page.fill('#kmsum', str(a * b)); page.click('#modal >> text=OK'); page.wait_for_timeout(300)
    t = page.inner_text('#modal'); assert 'Help make Somo better' in t and 'cannot break anything' in t and 'Nothing to send yet' in t
    first = page.evaluate("()=>fbItems()[0].id")
    # a word on the screen: correct it, save → back in the menu
    page.click('.fbit >> nth=0'); page.wait_for_timeout(100); page.fill('#eluo', 'guok matin'); page.click('#modal >> text=Save'); page.wait_for_timeout(300)
    assert page.evaluate("(id)=>S.edits[id].luo", first) == 'guok matin' and 'Help make Somo better' in page.inner_text('#modal') and '1 to send' in page.inner_text('#modal')
    # only a note, same Dholuo → a note for the Dholuo super-helper (not "this is right")
    page.click('.fbit >> nth=0'); page.fill('#enote', 'in Siaya we say it differently'); page.click('#modal >> text=Save'); page.wait_for_timeout(200)
    n = page.evaluate("()=>S.notes[0]"); assert n['lang'] == 'luo' and n['text'] == 'in Siaya we say it differently' and n['id'] == first
    # cancel and the back gesture also lead back to the menu
    page.click('.fbit >> nth=0'); page.click('#modal >> text=Cancel'); page.wait_for_timeout(100); assert 'Help make Somo better' in page.inner_text('#modal')
    page.click('.fbit >> nth=0'); page.go_back(); page.wait_for_timeout(200); assert 'Help make Somo better' in page.inner_text('#modal')
    # something else → for the admin
    page.click('text=💬 Something else'); page.fill('#kmt', 'Lesson is too long for small children'); page.click('#modal >> text=✓ Save'); page.wait_for_timeout(200)
    n = page.evaluate("()=>S.notes[1]"); assert n['lang'] == 'admin' and 'lesson' in n['ctx'] and n['unit']
    assert 'Help make Somo better' in page.inner_text('#modal')
    # quick edit: a pen on the exercise, straight to the word and back to the lesson
    page.click('text=Quick edit'); page.click('#modal >> text=Back to the lesson'); page.wait_for_timeout(200)
    assert page.locator('#exb .pen').count() >= 1
    page.click('#exb .pen >> nth=0'); page.wait_for_timeout(100); page.click('#modal >> text=Cancel'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[view, !!$('modal')]") == ['ses', False]
    # the outbox from the lesson, and back to the lesson
    page.click('.sxtop .km'); page.wait_for_timeout(100); page.click('#modal .kmsend .chip'); page.wait_for_timeout(600)
    t = page.inner_text('#app'); assert 'To send' in t and 'Corrections (1)' in t and 'Notes (2)' in t and 'Back to the lesson' in t
    page.on('dialog', lambda d: d.accept())
    page.click('.ropt:has-text("guok matin") >> button'); page.wait_for_timeout(400)
    assert page.evaluate("(id)=>S.edits[id]", first) is None
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'ses'
    data = page.evaluate("async()=>{const d=await collect(0);return d.notes.map(n=>n.lang)}"); assert data == ['luo', 'admin']
    assert page.errors == [], page.errors

def test_feedback_from_the_helper_area(page):
    start(page); page.evaluate("()=>{helper=true;go('helper')}")
    assert 'Feedback and ideas' in page.inner_text('#app')
    page.click('#app .hmore'); assert 'somo@nawiri-pamoja.org' in page.inner_text('#app')      # the e-mail line is under “More ⋯” (#312)
    page.click('text=💬 Write to Nawiri Pamoja'); page.fill('#kmt', 'Can we have more stories?'); page.click('#modal >> text=✓ Save'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[S.notes.at(-1).lang, S.notes.at(-1).ctx, !!$('modal'), view]") == ['admin', 'helper area', False, 'helper']
    assert page.errors == [], page.errors

def test_super_helper_sees_a_note(page):
    start(page); page.wait_for_timeout(1500)            # let the start-up queue check pass
    page.evaluate("""()=>{S.sup={key:'x',name:'Achieng',langs:['luo'],pin:'p'};helper=true;
      REVQ=[{q:'note:ani_dog|d1|5',kind:'note',lang:'luo',id:'ani_dog',opts:[{c:'abcdefabcdef',by:'Teacher Mary',at:5,text:'we say guok here',unit:PATH[0].id}]}];go('rev',{})}""")
    t = page.inner_text('#app'); assert 'tap to read' in t and '✎ Fix it now' in t and 'Not OK – to the admin' in t   # folded (#148)
    page.click('text=tap to read'); page.wait_for_timeout(100)
    t = page.inner_text('#app'); assert 'we say guok here' in t and 'Teacher Mary' in t
    page.click('text=🚩 Not OK – to the admin'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.rev.ans.abcdefabcdef.a") == 'fwd' and 'All checked' in page.inner_text('#app')
    # the admin's view of a passed-on note: make an issue with a comment
    # (queue.json since #149: `by` = "Helper N", `fwd` = a role; the old queue above, with names, still shows)
    page.evaluate("""()=>{S.sup.langs=['en','admin'];S.rev.ans={};REVQ=[{q:'note:ani_dog|d1|5',kind:'note',lang:'admin',id:'ani_dog',opts:[{c:'abcdefabcdef',by:'Helper 1',at:5,text:'we say guok here',fwd:'the Dholuo super-helper'}]}];go('rev',{})}""")
    t = page.inner_text('#app'); assert 'Passed on to you by the Dholuo super-helper' in t and 'to the admin' not in t and 'we say guok here' not in t
    page.click('text=tap to read'); page.wait_for_timeout(100); t = page.inner_text('#app'); assert 'we say guok here' in t and 'Helper 1' in t
    page.click('text=🐙 Make an issue'); page.fill('#riss', 'Translation: we say guok here'); page.click('#rissgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.rev.ans.abcdefabcdef") == {'a': 'issue', 'v': 'Translation: we say guok here', 'at': page.evaluate("()=>S.rev.ans.abcdefabcdef.at")}
    assert page.errors == [], page.errors

def test_app_open_twice_does_not_lose_answers(browser, app_url):
    from conftest import open_page
    c, a = open_page(browser, app_url)
    a.evaluate("()=>{S.sup={key:'x',name:'Philipp',langs:['en','admin'],pin:pinHash('1234')};S.helper={name:'Philipp',ok:true};save()}")
    b = c.new_page(); b.goto(app_url); b.wait_for_timeout(800)                       # the same app open a second time
    a.evaluate("()=>{S.rev.ans.abcdefabcdef={a:'no',at:Date.now()};S.notes.push({id:'',lang:'admin',text:'from A',at:Date.now()});save()}")
    b.wait_for_timeout(300)
    b.evaluate("()=>{S.set.openAll=!S.set.openAll;save()}")                          # the other copy saves something else
    a.reload(); a.wait_for_timeout(500)
    assert a.evaluate("()=>[!!S.rev.ans.abcdefabcdef, S.notes.some(n=>n.text==='from A')]") == [True, True]
    c.close()


def test_notes_know_the_exact_screen_and_sending_returns_to_the_lesson(page):
    start(page); page.evaluate("()=>{pickP('p1');S.helper.name='T';S.helper.ok=true;save();helper=true}")
    page.evaluate("()=>{openUnit(PATH.find(u=>u.kind==='LT').id);ses.i=ses.q.findIndex(e=>e.t==='write');render()}"); page.wait_for_timeout(300)
    page.evaluate("()=>{kmOther('km');$('kmt').value='the a is hard';kmOtherSave('km')}"); page.wait_for_timeout(100)
    n = page.evaluate("()=>S.notes.at(-1)")
    assert n['screen'] >= 2 and ('screen %d of' % n['screen']) in n['ctx'] and 'guided tracing' in n['ctx'] and 'letter' in n['ctx'], n
    page.evaluate("()=>{closeModal();go('outbox',{lesson:true})}"); page.wait_for_timeout(300)
    page.evaluate("()=>afterSend()"); page.wait_for_timeout(100)
    assert page.evaluate("()=>view") == 'ses'                                      # after sending: back to the exercise
    page.evaluate("()=>{quitSession();go('outbox')}"); page.evaluate("()=>afterSend()"); assert page.evaluate("()=>view") == 'helper'
    assert page.errors == [], page.errors


def test_super_helper_device_locks_for_the_next_child(page):
    """Issue #49: on a super-helper's device a child must not find helper mode open, and "Send" always needs the PIN."""
    start(page)
    page.evaluate("()=>{S.sup={key:'x',name:'Achieng',langs:['luo'],pin:pinHash('2580')};S.helper={name:'Achieng',ok:true};delete S.pinLock;S.pinTries=0;save();pickP('p1')}")
    page.evaluate("()=>openUnit(PATH.find(u=>u.kind==='W').id)"); page.wait_for_timeout(300)
    page.click('.sxtop .km'); page.wait_for_timeout(100); page.fill('#kmpin', '2580'); page.wait_for_timeout(200)
    assert page.evaluate("()=>helper") is True and 'Help make Somo better' in page.inner_text('#modal')
    page.click('text=Quick edit'); assert page.evaluate("()=>QUICK") is True
    # she hands the device on: the logo (→ main menu, issue #51) closes helper mode
    page.evaluate("()=>{closeModal();quitSession();go('me')}"); page.click('#hhome'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[view, helper, QUICK]") == ['who', False, False]
    page.evaluate("()=>{helper=true;QUICK=true;pickP('p1')}")                        # picking a profile closes it too
    assert page.evaluate("()=>[view, helper, QUICK]") == ['home', False, False]
    page.evaluate("()=>openUnit(PATH.find(u=>u.kind==='W').id)"); page.wait_for_timeout(300)
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    assert 'Super-helper PIN' in page.inner_text('#modal') and page.locator('#kmpin').count() == 1   # ✎ Jokony asks again
    # even with helper mode open, "Send" asks for the PIN first; a wrong PIN sends nothing
    page.evaluate("""()=>{closeModal();helper=true;CONFIG.sendUrl=CONFIG.sendUrl||'http://127.0.0.1:9';window.SENT=0;
      window.fetch=async()=>{SENT++;return {ok:true,json:async()=>({ok:true})}};S.lastSend=0;S.edits.ani_dog={luo:'guok?',at:Date.now()};save();sendAll()}""")
    page.wait_for_timeout(200); assert 'Super-helper PIN' in page.inner_text('#modal')
    page.fill('#sendpin', '1111'); page.wait_for_timeout(500)
    assert page.evaluate("()=>[SENT, !!$('sendpin'), S.pinTries]") == [0, True, 1]
    page.click('#modal >> text=Not now'); page.evaluate("()=>sendAll()"); page.wait_for_timeout(200)
    page.fill('#sendpin', '2580'); page.wait_for_timeout(800)
    assert page.evaluate("()=>SENT") == 1 and 'Sent.' in page.inner_text('#modal')


def test_direction_and_start_are_fixed_when_a_profile_is_made(page):
    """Issue #21: one profile = one learning path. "Me" has no direction chips and nothing changes dir/start later."""
    start(page)
    page.evaluate("()=>{go('newp',{step:1});ctx.av='🐘';ctx.step=2;render()}"); page.wait_for_timeout(100)
    page.fill('#pname', 'Ann'); page.click('.go'); page.wait_for_timeout(100)    # the name is required (#132)
    page.click('.starts button >> nth=0'); page.click('#app .go'); page.wait_for_timeout(200)   # Achako: dir 'en', start 'A' (tap marks, ▶ chooses, #22)
    pid = page.evaluate("()=>S.cur"); assert page.evaluate("()=>[P().dir, P().start]") == ['en', 'A']
    page.evaluate("()=>go('me')"); page.wait_for_timeout(200)
    t = page.inner_text('#app'); assert 'Dholuo → English' not in t and 'English → Dholuo' not in t
    assert page.locator('#app .chip').count() == 0
    assert page.evaluate("()=>typeof setDir") == 'undefined'
    for v in ['home', 'dict', 'me']:
        page.evaluate("(v)=>go(v)", v); page.wait_for_timeout(100)
    page.evaluate("()=>{helper=true;go('helper')}"); page.wait_for_timeout(200)
    assert 'English → Dholuo' not in page.inner_text('#app') and 'Dholuo → English' not in page.inner_text('#app')
    page.evaluate("()=>{helper=false;go('who')}"); page.wait_for_timeout(100)
    p = page.evaluate("(id)=>{const p=JSON.parse(localStorage.np2).profiles.find(x=>x.id===id);return [p.dir,p.start]}", pid)
    assert p == ['en', 'A']
    assert page.errors == [], page.errors
