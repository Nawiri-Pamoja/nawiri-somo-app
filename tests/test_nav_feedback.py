"""Android back button, feedback from inside a lesson, and the "to send" overview."""
import json

def start(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{},streak:0}];S.cur=null;save();helper=false;go('who')}""")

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
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'home'
    page.go_back(); page.wait_for_timeout(200); assert page.evaluate("()=>view") == 'who'
    assert page.evaluate("()=>NAVTRAP") is False                                    # on the first screen back closes the app again
    assert page.errors == [], page.errors

def test_feedback_in_a_lesson_and_the_outbox(page):
    start(page); page.evaluate("()=>{pickP('p1');S.helper.name='Teacher Mary';S.helper.ok=true;save()}")
    page.evaluate("()=>openUnit(PATH.find(u=>u.kind==='W').id)"); page.wait_for_timeout(300)
    page.click('.sxtop .fb'); page.wait_for_timeout(100)
    assert '× ' in page.inner_text('#modal')                                         # children meet the sum first
    a, b = page.evaluate("()=>FBG"); page.fill('#fbsum', str(a * b)); page.click('#modal >> text=OK'); page.wait_for_timeout(100)
    t = page.inner_text('#modal'); assert 'Something not right?' in t
    first = page.evaluate("()=>fbItems()[0].id")
    page.fill('#fbt', 'The voice says it too fast'); page.click('.fbl[data-l="en"]'); page.click('text=💬 Save the note'); page.wait_for_timeout(100)
    n = page.evaluate("()=>S.notes[0]"); assert n['text'] == 'The voice says it too fast' and n['lang'] == 'en' and n['id'] == first and n['unit']
    assert page.evaluate("()=>[view, !!$('modal')]") == ['ses', False]               # back in the lesson
    page.click('.sxtop .fb'); page.wait_for_timeout(100)                              # helper mode now: straight to the sheet
    page.click('.fbit >> nth=0'); page.wait_for_timeout(100)
    page.fill('#eluo', 'guok matin'); page.evaluate("()=>saveEdit()"); page.wait_for_timeout(100)
    assert page.evaluate("(id)=>S.edits[id].luo", first) == 'guok matin'
    # the outbox shows both, one can be taken out again
    page.evaluate("()=>{quitSession();go('helper')}"); page.wait_for_timeout(300)
    page.click('text=📤 Send'); page.wait_for_timeout(500)
    t = page.inner_text('#app'); assert 'To send' in t and 'Corrections (1)' in t and 'Notes (1)' in t and 'guok matin' in t and 'too fast' in t and 'Send all 2' in t
    page.on('dialog', lambda d: d.accept())
    page.click('.ropt:has-text("guok matin") >> button'); page.wait_for_timeout(400)
    assert page.evaluate("(id)=>S.edits[id]", first) is None and 'Send it' in page.inner_text('#app')
    data = page.evaluate("async()=>{const d=await collect(0);return {n:d.notes.length,e:Object.keys(d.edits).length}}")
    assert data == {'n': 1, 'e': 0}
    assert page.errors == [], page.errors

def test_super_helper_sees_a_note(page):
    start(page)
    page.evaluate("""()=>{S.sup={key:'x',name:'Achieng',langs:['luo'],pin:'p'};helper=true;
      REVQ=[{q:'note:ani_dog|d1|5',kind:'note',lang:'luo',id:'ani_dog',opts:[{c:'abcdefabcdef',by:'Teacher Mary',at:5,text:'we say guok here',unit:PATH[0].id}]}];go('rev',{})}""")
    t = page.inner_text('#app'); assert 'we say guok here' in t and 'Teacher Mary' in t and '✎ Fix it now' in t
    page.click('text=✓ Done'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.rev.ans.abcdefabcdef.a") == 'ok' and 'All checked' in page.inner_text('#app')
    assert page.errors == [], page.errors
