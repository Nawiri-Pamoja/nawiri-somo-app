"""#208: a screen speaks by itself once, when the child arrives at it. Drawing the same task again (a helper's "Save" in
the word sheet, "✓ Keep", closing the sheet or the contribution menu, quick edit) starts no sound; 🔊 and the next task
speak as before. The letter introduction speaks in one chain: the spoken instruction, the letter's sound, the key word.
Play log and fake Audio as in test_instructions.py (`SPY`, `REC`): a fake recording "plays" until the test ends it."""
from test_instructions import SPY, REC, KID

SOUNDS = "()=>LOG.filter(x=>x!=='play')"          # what was asked to play: recordings (id|lang) and the device voice (tts:…)
PLAYS = "()=>LOG.filter(x=>x==='play').length"
SAVE = '#modal .row3 button.btn:not(.alt)'        # "Save" of the word sheet
LION = """(q)=>{helper=true; const pool=['ani_lion','ani_elephant','ani_dog','ani_cat'].map(I);
  startSession({id:null,en:'Test'}, q==='pick' ? [pk(pool[0],'a>p',pool,3), pk(pool[1],'a>p',pool,3)] : [{t:'meet',it:pool[0]}, {t:'meet',it:pool[2]}])}"""


def sounds(page):
    return page.evaluate(SOUNDS)


def test_pick_speaks_once_not_after_save_in_the_word_sheet(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    for k in ['ani_lion|en', 'ani_elephant|en']: page.evaluate(REC, k)
    page.evaluate(LION, 'pick'); page.wait_for_timeout(300)
    assert sounds(page) == ['ani_lion|en']                                          # arriving: the word, once
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    page.locator('#modal .kmw').first.click(); page.wait_for_timeout(100)           # the lesson's word
    assert 'lion' in page.inner_text('#modal h3')
    page.click(SAVE); page.wait_for_timeout(400)
    assert sounds(page) == ['ani_lion|en'] and page.locator('#modal .kmw2').count() >= 1   # back in the menu, silent
    page.locator('#modal .kmw2').first.click(); page.wait_for_timeout(100)          # "Also on this screen"
    page.click(SAVE); page.wait_for_timeout(400)
    assert sounds(page) == ['ani_lion|en']
    page.click('#modal >> text=Back to the lesson'); page.wait_for_timeout(400)
    assert sounds(page) == ['ani_lion|en'] and page.locator('#modal').count() == 0
    page.click('#exb .bigspk'); page.wait_for_timeout(300)                          # 🔊 as before
    assert sounds(page) == ['ani_lion|en'] * 2
    # the answer speaks as before, and the next task speaks once when it comes
    page.locator('#exb .opt').nth(page.evaluate("()=>pickSt(cur()).opts.findIndex(o=>o.id==='ani_lion')")).click()
    page.wait_for_function("()=>LOG.filter(x=>x==='ani_lion|en').length===3 && LOG[LOG.length-1]==='play'")
    page.evaluate("()=>{const a=FAKE[FAKE.length-1]; if(a.onended) a.onended()}")   # #248: the screen goes on when the answer's clip ended
    page.wait_for_function("()=>ses && ses.i===1", timeout=4000); page.wait_for_timeout(300)
    assert sounds(page) == ['ani_lion|en'] * 3 + ['ani_elephant|en'], sounds(page)
    page.evaluate("()=>render()"); page.wait_for_timeout(300)
    assert sounds(page)[-1] == 'ani_elephant|en' and sounds(page).count('ani_elephant|en') == 1
    page.evaluate("()=>quitSession()")


def test_meet_quick_edit_keep_a_recording_plays_nothing_from_the_lesson(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'ani_lion|en')
    page.evaluate(LION, 'meet'); page.wait_for_timeout(300)
    assert sounds(page) == ['ani_lion|en']
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    page.click('#modal .kmq .chip'); page.wait_for_timeout(300)                     # quick edit on: the lesson is drawn again
    page.click('#modal >> text=Back to the lesson'); page.wait_for_timeout(300)
    assert sounds(page) == ['ani_lion|en'] and page.locator('#exb .pen').count() == 1
    page.click('#exb .pen'); page.wait_for_timeout(100)
    plays = page.evaluate(PLAYS)
    luo = page.locator('#modal .recline').first                                     # the Dholuo line
    luo.locator('button', has_text='Record').click(); page.wait_for_timeout(900)
    luo.locator('button', has_text='Stop').click(); page.wait_for_timeout(700)
    assert page.evaluate(PLAYS) == plays + 1                                        # the new clip plays back once (#136)
    luo.locator('button', has_text='Keep').click(); page.wait_for_timeout(400)
    assert page.evaluate("()=>haveLocal.has('ani_lion|luo')")
    page.click(SAVE); page.wait_for_timeout(400)                                    # the sheet closes, the lesson is drawn again
    assert page.locator('#modal').count() == 0
    assert sounds(page) == ['ani_lion|en'] and page.evaluate(PLAYS) == plays + 1, page.evaluate("()=>LOG")
    page.click('#exb .spk2 .spk:not(.luo-b)'); page.wait_for_timeout(300)           # 🔊 English as before
    assert sounds(page) == ['ani_lion|en'] * 2
    page.click('#exb .go'); page.wait_for_timeout(300)                              # the next screen speaks on arrival
    assert sounds(page) == ['ani_lion|en'] * 2 + ['tts:dog'], sounds(page)
    page.evaluate("()=>quitSession()")


LINTRO = """(l)=>{helper=true; const u=PATH.find(x=>x.kind==='LT'&&x.l===l); window.T={l, snd:lsound(l).id, kw:KEYW[l]};
  startSession({id:null,en:'Test'}, [{t:'lintro', l, u}, {t:'meet', it:I('ani_dog')}]); return T}"""


def test_letter_intro_chain_instruction_sound_key_word(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    t = page.evaluate("(l)=>({snd:lsound(l).id, kw:KEYW[l]})", 'm')
    for k in ['ins_letter', t['snd'], t['kw']]: page.evaluate(REC, k + '|luo')
    page.evaluate(LINTRO, 'm'); page.wait_for_timeout(2500)                         # an instruction of 2.5 s
    assert sounds(page) == ['ins_letter|luo']                                       # the screen's own sounds wait
    page.evaluate("()=>FAKE[0].onended()")                                          # the instruction ends
    page.wait_for_function("(s)=>LOG.includes(s)", arg=t['snd'] + '|luo', timeout=3000)
    page.wait_for_timeout(2200)
    assert sounds(page) == ['ins_letter|luo', t['snd'] + '|luo']                    # the key word waits for the sound's end
    page.evaluate("()=>FAKE[FAKE.length-1].onended()")                              # the letter's sound ends
    page.wait_for_function("(s)=>LOG.includes(s)", arg=t['kw'] + '|luo', timeout=3000)
    page.wait_for_timeout(300)
    assert sounds(page) == ['ins_letter|luo', t['snd'] + '|luo', t['kw'] + '|luo']
    # drawn again (quick edit on, ✎ on the key word, "Save"): nothing more
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    page.click('#modal .kmq .chip'); page.wait_for_timeout(100)
    page.click('#modal >> text=Back to the lesson'); page.wait_for_timeout(100)
    page.click('#exb .pen'); page.wait_for_timeout(100); page.click(SAVE); page.wait_for_timeout(2500)
    assert sounds(page) == ['ins_letter|luo', t['snd'] + '|luo', t['kw'] + '|luo'], sounds(page)
    page.click('#exb .keyw'); page.wait_for_timeout(300)                            # the key word's button as before
    assert sounds(page)[-1] == t['kw'] + '|luo' and len(sounds(page)) == 4
    page.evaluate("()=>quitSession()")


def test_letter_intro_without_an_instruction_sound_then_key_word(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    t = page.evaluate("(l)=>({snd:lsound(l).id, kw:KEYW[l]})", 'o')
    for k in [t['snd'], t['kw']]: page.evaluate(REC, k + '|luo')
    page.evaluate(LINTRO, 'o'); page.wait_for_timeout(300)
    assert sounds(page) == [t['snd'] + '|luo']
    page.evaluate("()=>FAKE[FAKE.length-1].onended()"); page.wait_for_timeout(300)
    assert sounds(page) == [t['snd'] + '|luo']                                      # as before: 1.8 s after the sound began
    page.wait_for_function("(s)=>LOG.includes(s)", arg=t['kw'] + '|luo', timeout=3000)
    page.evaluate("()=>render()"); page.wait_for_timeout(2200)
    assert sounds(page) == [t['snd'] + '|luo', t['kw'] + '|luo']
    page.evaluate("()=>quitSession()")


def test_letter_intro_without_recordings_is_silent_and_a_tap_ends_the_chain(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    page.evaluate(LINTRO, 't'); page.wait_for_timeout(2500)
    assert sounds(page) == []
    page.evaluate("()=>quitSession()")
    # a syllable tapped while the letter's sound plays: the key word does not follow by itself
    t = page.evaluate("(l)=>({snd:lsound(l).id, kw:KEYW[l]})", 'm')
    for k in [t['snd'], t['kw']]: page.evaluate(REC, k + '|luo')
    page.evaluate("()=>{LOG.length=0}"); page.evaluate(LINTRO, 'm'); page.wait_for_timeout(300)
    page.locator('#exb .syls .syl').nth(1).click(); page.wait_for_timeout(2500)
    assert t['kw'] + '|luo' not in sounds(page), sounds(page)
    page.evaluate("()=>quitSession()")


def test_english_letter_intro_speaks_once(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(REC, 'abc_b|en')
    page.evaluate("()=>{helper=true; startSession({id:null,en:'Test'}, [{t:'eintro', it:I('abc_b')}, {t:'meet', it:I('ani_dog')}])}")
    page.wait_for_timeout(300)
    assert sounds(page) == ['abc_b|en']
    page.click('.sxtop .km'); page.wait_for_timeout(100)
    page.click('#modal .kmq .chip'); page.wait_for_timeout(100)
    page.click('#modal >> text=Back to the lesson'); page.wait_for_timeout(300)
    page.evaluate("()=>render()"); page.wait_for_timeout(300)
    assert sounds(page) == ['abc_b|en']
    page.click('#exb .keyw'); page.wait_for_timeout(300)
    assert sounds(page) == ['abc_b|en'] * 2
    page.evaluate("()=>quitSession()")
