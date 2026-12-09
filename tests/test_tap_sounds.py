"""Issue #30: every tap teaches. With Dholuo recordings (faked here, as in test_instructions.py: the play log `LOG`, a fake
Audio that "plays" until the test ends it, so nothing depends on timing): first sound names the pictures once before the
child chooses (the card being named marked), a tap on a picture after the answer says its word; a Dholuo syllable tile,
letter tile, key and a letter in “find the letter” say their sound (the tap that completes the word: the word); the
keyboard says the word once when it opens; a Dholuo true/false sentence is read after the answer; a wrong answer in
“hear and tap the picture” (learner of English) says the Dholuo word, then the English. Without recordings all of it is
silent as before, and the reading check plays nothing new."""
from test_instructions import SPY, REC, KID

START = """(q)=>startSession({id:null,en:'Test'}, q)"""
LUO = "()=>LOG.filter(x=>x.endsWith('|luo'))"
END = "()=>{const a=FAKE[FAKE.length-1]; if(a&&a.onended) a.onended()}"        # the sound that plays now ends
RESET = "()=>{LOG.length=0; FAKE.length=0}"                                       # SPY only once per page: it wraps audioBlob
MARK = "()=>[...document.querySelectorAll('#exb .opts .opt')].map(b=>b.classList.contains('sel'))"


def luo_log(page):
    return page.evaluate(LUO)


def wait_luo(page, n):
    page.wait_for_function(f"(n)=>({LUO})().length>=n && LOG[LOG.length-1]==='play'", arg=n)


def rec(page, ids):
    for i in ids: page.evaluate(REC, i + '|luo')


def first_task(page, l='m'):
    """a first-sound task with three pictures, built as the lesson builds it; returns [answer, option ids in screen order]"""
    page.evaluate("(l)=>{window.T=firstSound(l,1)[0]}", l)
    return page.evaluate("()=>[T.ans, T.opts.map(o=>o.id), lsound(T.l).id]")


def test_first_sound_names_the_pictures_once_in_order_with_the_mark(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    assert len(opts) == 3
    rec(page, [snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1)
    assert luo_log(page) == [snd + '|luo'] and page.evaluate(MARK) == [False] * 3     # the letter's sound first, nothing marked
    for i, o in enumerate(opts):
        page.evaluate(END); wait_luo(page, i + 2)
        assert luo_log(page)[-1] == o + '|luo'
        assert page.evaluate(MARK) == [j == i for j in range(3)], i                    # the card being named carries the mark
        assert page.evaluate("()=>getComputedStyle(document.querySelectorAll('#exb .opts .opt')[%d]).borderColor" % i) == \
            page.evaluate("()=>{const d=document.createElement('div');d.style.color='var(--sun)';document.body.append(d);const c=getComputedStyle(d).color;d.remove();return c}")
    page.evaluate(END); page.wait_for_function(f"()=>!({MARK})().some(x=>x)")
    page.wait_for_timeout(500)
    assert luo_log(page) == [snd + '|luo'] + [o + '|luo' for o in opts]                 # each name once
    assert page.locator('#exb .under.ghost').count() == 3                                 # the words stay hidden until the answer
    # a re-render does not name them again; the 🔊 repeats the sound and the names
    page.evaluate("()=>{render(); LOG.length=0}"); page.wait_for_timeout(400)
    assert luo_log(page) == []
    page.click('#exb .card.prompt .spk'); wait_luo(page, 1)
    assert luo_log(page) == [snd + '|luo']
    page.evaluate(END); wait_luo(page, 2)
    assert luo_log(page)[-1] == opts[0] + '|luo' and page.evaluate(MARK)[0]
    page.evaluate("()=>quitSession()")


def test_a_tap_during_the_names_answers_and_stops_them(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, [snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); page.evaluate(END); wait_luo(page, 2)                              # the first picture is being named
    wrong = next(i for i, o in enumerate(opts) if o != ans)
    page.evaluate("()=>{window.NAMING=FAKE[FAKE.length-1]; LOG.length=0}")
    page.locator('#exb .opts .opt').nth(wrong).click()
    page.wait_for_function(f"()=>({LUO})().length>=1")
    assert page.evaluate("()=>[cur().st.sel, NAMING.paused]") == [wrong, True]           # answered at once, the name stopped
    page.wait_for_timeout(700)
    assert luo_log(page) == [ans + '|luo']                                                 # the answer's word as today, no further name
    assert page.evaluate(MARK) == [False] * 3
    page.evaluate("()=>quitSession()")


def test_a_picture_without_a_recording_is_skipped_none_only_the_sound(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, [snd, opts[0], opts[2]])
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); page.evaluate(END); wait_luo(page, 2); page.evaluate(END); wait_luo(page, 3)
    assert luo_log(page) == [snd + '|luo', opts[0] + '|luo', opts[2] + '|luo']
    assert page.evaluate(MARK) == [False, False, True]
    page.evaluate("()=>quitSession()")
    # no picture recorded: only the letter's sound, as today
    page.evaluate(RESET); first_task(page)
    page.evaluate("()=>{const o=T.opts.map(x=>x.id); window.T.opts.forEach(x=>{haveLocal.delete(x.id+'|luo')})}")
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); page.evaluate(END); page.wait_for_timeout(800)
    assert luo_log(page) == [snd + '|luo'] and page.evaluate(MARK) == [False] * 3
    page.evaluate("()=>quitSession()")


def test_the_names_wait_for_the_spoken_instruction(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, ['ins_first', snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    page.wait_for_function("()=>LOG.includes('play')"); page.wait_for_timeout(300)
    assert luo_log(page) == ['ins_first|luo']                                              # the instruction first, the sounds wait
    page.evaluate("()=>FAKE[0].onended()"); wait_luo(page, 2)
    assert luo_log(page) == ['ins_first|luo', snd + '|luo']
    page.evaluate(END); wait_luo(page, 3)
    assert luo_log(page)[-1] == opts[0] + '|luo'
    page.evaluate("()=>quitSession()")


def test_after_the_answer_a_tap_on_a_picture_says_its_word_and_flashes_its_letter(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, [snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1)
    wrong = next(i for i, o in enumerate(opts) if o != ans); right = opts.index(ans)
    page.locator('#exb .opts .opt').nth(wrong).click()                                     # a wrong answer: the screen waits for ▶
    page.wait_for_function(f"()=>({LUO})().slice(-1)[0]==='{ans}|luo'")
    before = page.evaluate("()=>JSON.stringify([ses.i, ses.graded, ses.right, ses.fast, cur().st.sel, ses.q.length, P().skill||{}])")
    page.wait_for_timeout(900)                                                              # the pictures ignore taps for 0.8 s after the answer
    other = next(i for i in range(3) if i not in (wrong, right))
    for i in [other, right]:
        page.evaluate("()=>{LOG.length=0}")
        page.locator('#exb .opts .opt').nth(i).click()
        page.wait_for_function(f"()=>({LUO})().length>=1")
        assert luo_log(page) == [opts[i] + '|luo'], i
    assert page.locator('#exb .opts .opt').nth(right).locator('.under b.hlt.fl').count() == 1   # its first letter lights up
    assert page.evaluate("()=>getComputedStyle(document.querySelector('#exb .under b.hlt.fl')).animationIterationCount") == '2'  # a short flash, not endless
    after = page.evaluate("()=>JSON.stringify([ses.i, ses.graded, ses.right, ses.fast, cur().st.sel, ses.q.length, P().skill||{}])")
    assert after == before                                                                  # nothing counted twice
    page.click('#exb .go'); page.wait_for_timeout(200)
    assert page.evaluate("()=>[ses.graded, ses.i]") == [1, 1]                               # ▶ goes on as before (the re-ask follows)
    page.evaluate("()=>quitSession()")


def test_a_quick_second_tap_after_the_answer_does_not_replace_the_answers_word(page):
    """Found by the review of #30: a wrong picture tapped twice in a row stopped the answer's word and said the wrong one."""
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, [snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1)
    wrong = next(i for i, o in enumerate(opts) if o != ans)
    page.evaluate("""(i)=>{const b=document.querySelectorAll('#exb .opts .opt')[i]; b.click(); window.N0=LOG.length;
      return new Promise(r=>setTimeout(()=>{document.querySelectorAll('#exb .opts .opt')[i].click(); r()},150))}""", wrong)
    page.wait_for_timeout(300)
    assert luo_log(page)[-1] == ans + '|luo'                                                # the second tap said nothing
    assert page.evaluate("()=>LOG[LOG.length-1]") == 'play'                                 # and the answer's word still plays
    assert page.locator('#exb .under b.hlt.fl').count() == 0
    page.wait_for_timeout(700)                                                              # later the same tap teaches
    page.locator('#exb .opts .opt').nth(wrong).click()
    page.wait_for_function(f"()=>({LUO})().slice(-1)[0]==='{opts[wrong]}|luo'")
    page.evaluate("()=>quitSession()")


def test_only_a_letter_at_the_start_of_the_word_lights_up(page):
    """Found by the review of #30: hiFirst() marks the lesson's letter wherever it first stands in a word (the last a of
       Kenya); in a task about the first sound only a mark at the start of the word may flash."""
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    for _ in range(60):                                         # a task with a wrong picture whose word holds the letter further on
        ans, opts, snd = first_task(page, 'a')
        inside = [i for i, o in enumerate(opts) if o != ans and page.evaluate("(i)=>luoOf(I(i)).toLowerCase().indexOf('a')", o) > 0]
        if inside: break
    assert inside, 'no first-sound task of a with the letter inside a wrong word'
    rec(page, [snd] + opts)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1)
    page.locator('#exb .opts .opt').nth(inside[0]).click()                                  # a wrong answer: the screen waits for ▶
    page.wait_for_timeout(900)
    for i, o in enumerate(opts):
        page.locator('#exb .opts .opt').nth(i).click()
        page.wait_for_function(f"()=>({LUO})().slice(-1)[0]==='{o}|luo'")
        starts = page.evaluate("(i)=>luoOf(I(i)).toLowerCase().startsWith('a')", o)
        assert page.locator('#exb .opts .opt').nth(i).locator('.under b.hlt.fl').count() == (1 if starts else 0), o
    assert page.locator('#exb .opts .opt').nth(inside[0]).locator('.under b.hlt').count() == 1   # the old red mark stays
    assert page.locator('#exb .opts .opt').nth(opts.index(ans)).locator('.under b.hlt.fl').count() == 1
    page.evaluate("()=>quitSession()")


def test_without_the_letters_sound_the_first_mark_waits_for_the_instruction(page):
    """Found by the review of #30: with the instruction and the pictures recorded but not the letter's sound, the first
       card was marked while the instruction still played."""
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    ans, opts, snd = first_task(page)
    rec(page, ['ins_first'] + opts)
    page.evaluate("()=>{S.set.sw=false; startSession({id:null,en:'Test'},[T])}")
    page.wait_for_function("()=>LOG.includes('play')"); page.wait_for_timeout(500)
    assert luo_log(page) == ['ins_first|luo'] and page.evaluate(MARK) == [False, False, False]
    page.evaluate("()=>FAKE[0].onended()"); wait_luo(page, 2)
    assert luo_log(page) == ['ins_first|luo', opts[0] + '|luo'] and page.evaluate(MARK) == [True, False, False]
    page.evaluate("()=>quitSession()")


def _arr_word(page):
    return page.evaluate("""()=>{const w=decWords(LIT_SEQ,true).find(it=>{const s=sylTiles(luoOf(it)); return s&&s.length>=2&&new Set(s).size===s.length&&s.every(x=>sylItem(x))});
      window.T={t:'arr', it:w, lang:'luo', spell:true, parts:sylTiles(luoOf(w)), extra:'syl', known:LIT_SEQ}; return [w.id, T.parts.map(x=>sylItem(x).id)]}""")


def test_syllable_tiles_say_their_syllable_the_last_tap_the_word(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    wid, syls = _arr_word(page)
    rec(page, [wid] + syls)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); assert luo_log(page) == [wid + '|luo']                              # the word once at the start, as today
    page.evaluate(END)
    order = page.evaluate("()=>{const st=cur().st, u=[]; st.parts.forEach(p=>u.push(st.tiles.findIndex((t,k)=>t===p&&!u.includes(k)))); return u}")
    for n, k in enumerate(order):
        page.locator('#exb .tiles .tile').nth(k).click()
        wait_luo(page, n + 2)
        assert luo_log(page)[-1] == (syls[n] if n < len(order) - 1 else wid) + '|luo', n
    assert luo_log(page) == [wid + '|luo'] + [s + '|luo' for s in syls[:-1]] + [wid + '|luo']   # the completing tap: the word, not the tile
    page.evaluate("()=>quitSession()")


def test_letter_tiles_say_the_letter_english_tiles_stay_silent(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    r = page.evaluate("""()=>{const w=decWords(LIT_SEQ,true).find(it=>LG(luoOf(it)).length>=3&&LG(luoOf(it)).every(g=>lsound(g)));
      window.T=Object.assign(arrSpell(w,'luo'),{known:LIT_SEQ}); return [w.id, lsound(LG(luoOf(w))[0]).id, LG(luoOf(w))[0]]}""")
    wid, snd, g = r
    rec(page, [wid, snd])
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); page.evaluate(END)
    k = page.evaluate("(g)=>cur().st.tiles.indexOf(g)", g)
    page.locator('#exb .tiles .tile').nth(k).click(); wait_luo(page, 2)
    assert luo_log(page) == [wid + '|luo', snd + '|luo']
    page.evaluate("()=>quitSession()")
    # English spelling: the tiles stay silent although Dholuo sounds of these letters exist
    page.evaluate(RESET)
    page.evaluate("()=>{window.T=arrSpell(I('ani_dog'),'en')}")
    rec(page, [page.evaluate("(g)=>lsound(g).id", g) for g in 'dog'])
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])"); page.wait_for_timeout(300)
    for i in range(2):
        page.evaluate("()=>{LOG.length=0}")
        k = page.evaluate("(g)=>cur().st.tiles.indexOf(g)", 'dog'[i])
        page.locator('#exb .tiles .tile').nth(k).click(); page.wait_for_timeout(400)
        assert page.evaluate("()=>LOG") == [], i
    page.evaluate("()=>quitSession()")


def test_keyboard_says_the_word_once_keys_their_letter_last_key_the_word(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    r = page.evaluate("""()=>{const w=decWords(LIT_SEQ,true).find(it=>{const t=LG(luoOf(it)); return t.length===3&&new Set(t).size===3&&t.every(g=>lsound(g))});
      window.T={t:'kb', it:w, keys:LIT_SEQ}; return [w.id, LG(luoOf(w)), LG(luoOf(w)).map(g=>lsound(g).id)]}""")
    wid, target, snds = r
    rec(page, [wid] + snds)
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])")
    wait_luo(page, 1); assert luo_log(page) == [wid + '|luo']                              # the word when the screen opens
    page.evaluate("()=>render()"); page.wait_for_timeout(300)
    assert luo_log(page) == [wid + '|luo']                                                  # a re-render does not play it again
    page.evaluate(END)
    for n, g in enumerate(target):
        page.locator('#exb .kbd .key').nth(page.evaluate("(g)=>[...document.querySelectorAll('#exb .kbd .key')].findIndex(b=>b.textContent===g)", g)).click()
        wait_luo(page, n + 2)
    assert luo_log(page) == [wid + '|luo', snds[0] + '|luo', snds[1] + '|luo', wid + '|luo']   # the last key: the word
    page.evaluate("()=>quitSession()")


def test_find_the_letter_says_the_tapped_letter_right_and_wrong(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    page.evaluate("()=>{window.T=Object.assign(findEx('m',['a','m','o']),{lt:ltId('m')})}")
    cells = page.evaluate("()=>T.cells")
    rec(page, sorted({page.evaluate("(g)=>lsound(g).id", c) for c in cells}))
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])"); page.wait_for_timeout(200)
    assert luo_log(page) == []
    right = cells.index('m'); wrong = next(i for i, c in enumerate(cells) if c != 'm')
    page.locator('#exb .fgrid .fc').nth(right).click(); wait_luo(page, 1)
    assert luo_log(page) == ['syl_ma|luo']
    page.locator('#exb .fgrid .fc').nth(wrong).click(); wait_luo(page, 2)
    assert luo_log(page) == ['syl_ma|luo', page.evaluate("(g)=>lsound(g).id", cells[wrong]) + '|luo']
    page.evaluate("()=>quitSession()")
    # the English letter lessons' “find the letter” stays silent
    page.evaluate(RESET)
    page.evaluate("()=>{const u=PATH.find(x=>x.kind==='EL'); window.T=engLetterSession(u).find(e=>e.t==='find')}")
    rec(page, sorted({page.evaluate("(g)=>(lsound(g)||{id:'none'}).id", c) for c in page.evaluate("()=>T.cells")}))
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])"); page.wait_for_timeout(200)
    page.locator('#exb .fgrid .fc').nth(0).click(); page.wait_for_timeout(600)
    assert luo_log(page) == []
    page.evaluate("()=>quitSession()")


def test_true_false_reads_a_dholuo_sentence_after_the_answer(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    sid = page.evaluate("()=>{window.T=tfLuo(1)[0]; return T.sayIt.id}")
    rec(page, [sid])
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])"); page.wait_for_timeout(300)
    assert luo_log(page) == []                                                              # nothing before the answer
    page.locator('#exb .tfb').nth(0 if page.evaluate("()=>T.truth") else 1).click(); wait_luo(page, 1)
    assert luo_log(page) == [sid + '|luo']
    page.evaluate("()=>quitSession()")
    # an English sentence as today
    page.evaluate(RESET)
    page.evaluate("()=>{window.T=tfFrom(GEN.this,1,'en')[0]}")
    page.evaluate("()=>startSession({id:null,en:'Test'},[T])"); page.wait_for_timeout(200)
    page.locator('#exb .tfb').nth(0).click()
    page.wait_for_function("()=>LOG.some(x=>x.startsWith('tts:'))")
    assert luo_log(page) == []
    page.evaluate("()=>quitSession()")


def test_hear_and_tap_wrong_says_dholuo_then_english(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    rec(page, ['ani_dog'])
    q = """()=>{const pool=['ani_dog','ani_cat','ani_cow','ani_goat'].map(I); window.T=pk(pool[0],'a>p',pool,3);
      startSession({id:null,en:'Test'},[T])}"""
    page.evaluate(q); page.wait_for_function("()=>LOG.some(x=>x.startsWith('tts:'))")
    page.evaluate("()=>{LOG.length=0}")
    wrong = page.evaluate("()=>pickSt(cur()).opts.findIndex(o=>o.id!=='ani_dog')")
    page.locator('#exb .opt').nth(wrong).click(); wait_luo(page, 1)
    assert page.evaluate("()=>LOG") == ['ani_dog|luo', 'play']                             # the Dholuo word first
    page.evaluate(END); page.wait_for_function("()=>LOG.some(x=>x.startsWith('tts:'))")
    assert page.evaluate("()=>LOG")[2:] == ['tts:dog']                                      # then the English one
    page.evaluate("()=>quitSession()")
    # a right answer: only the English word, as today
    page.evaluate(RESET); page.evaluate(q); page.wait_for_function("()=>LOG.some(x=>x.startsWith('tts:'))")
    page.evaluate("()=>{LOG.length=0}")
    page.locator('#exb .opt').nth(page.evaluate("()=>pickSt(cur()).opts.findIndex(o=>o.id==='ani_dog')")).click()
    page.wait_for_function("()=>LOG.some(x=>x.startsWith('tts:'))"); page.wait_for_timeout(300)
    assert page.evaluate("()=>LOG") == ['tts:dog']
    page.evaluate("()=>quitSession()")


def test_without_recordings_every_screen_is_silent(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    first_task(page); arr = _arr_word(page)
    tasks = """()=>{const w=I('%s'), t=LG(luoOf(w)), pool=['ani_dog','ani_cat','ani_cow','ani_goat'].map(I);
      return [T, firstSound('m',1)[0], Object.assign(findEx('m',['a','m','o']),{lt:ltId('m')}), {t:'kb',it:w,keys:LIT_SEQ}, tfLuo(1)[0], pk(pool[0],'a>p',pool,3)]}""" % arr[0]
    page.evaluate(f"()=>{{window.Q=({tasks})(); startSession({{id:null,en:'Test'}}, Q)}}")
    page.wait_for_timeout(300)
    # arr: a tile; first sound; find: a right and a wrong letter; kb: a key; tf; a>p: a wrong picture
    page.locator('#exb .tiles .tile').nth(0).click(); page.wait_for_timeout(300)
    page.evaluate("()=>exDone(true)"); page.wait_for_timeout(500)
    assert page.evaluate(MARK) == [False] * 3
    page.locator('#exb .opts .opt').nth(0).click(); page.wait_for_timeout(200)
    page.locator('#exb .opts .opt').nth(1).click(); page.wait_for_timeout(200)
    page.evaluate("()=>exDone(true)")
    cells = page.evaluate("()=>cur().cells")
    page.locator('#exb .fgrid .fc').nth(cells.index('m')).click(); page.locator('#exb .fgrid .fc').nth(next(i for i, c in enumerate(cells) if c != 'm')).click()
    page.wait_for_timeout(400); page.evaluate("()=>exDone(true)"); page.wait_for_timeout(300)
    page.locator('#exb .kbd .key').nth(0).click(); page.wait_for_timeout(400); page.evaluate("()=>exDone(true)")
    page.locator('#exb .tfb').nth(0).click(); page.wait_for_timeout(400); page.evaluate("()=>{clearTimeout(ses.timer); exDone(true)}")
    page.wait_for_timeout(300); page.locator('#exb .opt').nth(page.evaluate("()=>pickSt(cur()).opts.findIndex(o=>o.id!=='ani_dog')")).click()
    page.wait_for_timeout(600)
    assert luo_log(page) == [] and 'play' not in page.evaluate("()=>LOG"), page.evaluate("()=>LOG")
    page.evaluate("()=>quitSession()")


def test_reading_check_plays_nothing_new(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    page.evaluate("()=>startCheck('p1')"); page.click('#exb .go'); page.wait_for_timeout(100)
    ex = page.evaluate("()=>[cur().kind, cur().opts.map(o=>o.id), lsound(cur().l).id, cur().ans]")
    assert ex[0] == 'first'
    rec(page, [ex[2]] + ex[1])
    page.evaluate("()=>{LOG.length=0; ses.ti=-1; render()}")                         # drawn as on arrival (#208: ses.fresh)
    wait_luo(page, 1); assert luo_log(page) == [ex[2] + '|luo']                          # the letter's sound, as today
    page.evaluate(END); page.wait_for_timeout(800)
    assert luo_log(page) == [ex[2] + '|luo'] and page.evaluate(MARK) == [False] * len(ex[1])   # no names
    # after the answer a tap on another picture says nothing (the check goes on by itself)
    page.evaluate("()=>{LOG.length=0}")
    wrong = next(i for i, o in enumerate(ex[1]) if o != ex[3])
    page.locator('#exb .opts .opt').nth(wrong).click(); page.wait_for_timeout(100)
    page.locator('#exb .opts .opt').nth(next(i for i in range(len(ex[1])) if i != wrong)).click()
    page.wait_for_timeout(300)
    assert luo_log(page) == [ex[3] + '|luo']                                                # only the answer's word, as today
    # true/false and the keyboard of the check: nothing new
    page.evaluate("()=>{clearTimeout(ses.timer); ses.i=ses.q.findIndex(e=>e.t==='tf'); render()}")
    rec(page, [page.evaluate("()=>cur().sayIt.id")])
    page.evaluate("()=>{LOG.length=0}"); page.locator('#exb .tfb').nth(0).click(); page.wait_for_timeout(500)
    assert luo_log(page) == []
    page.evaluate("()=>{clearTimeout(ses.timer); ses.i=ses.q.findIndex(e=>e.t==='kb'); LOG.length=0}")
    w = page.evaluate("()=>cur().it")
    rec(page, [w['id']] + page.evaluate("()=>LG(luoOf(cur().it)).map(g=>lsound(g).id)"))
    page.evaluate("()=>render()"); page.wait_for_timeout(400)
    page.locator('#exb .kbd .key').nth(0).click(); page.wait_for_timeout(500)
    assert luo_log(page) == []
    page.evaluate("()=>{clearTimeout(ses.timer); quitSession()}")
