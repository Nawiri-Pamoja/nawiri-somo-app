"""Issue #29 (A1b in #143, finding 5): the result screen speaks. It plays one line once, in the home language, with
`insPlay()`/`insHome()` like every instruction (#135): `ins_try_again` when the lesson is not passed yet, otherwise
`ins_well_done`; the first passed booklet plays `ins_book_done` instead (#162), never two lines. Learners of English hear
only the Dholuo recording (none → silent); learners of Dholuo hear nothing (#302). A tap stops it; a re-render plays
nothing. The text on the screen stays as it is."""
from test_instructions import SPY, REC, KID, keys_from_data
from test_first_book import FINISH

LES = "()=>PATH.find(x=>x.stage==='B'&&x.kind!=='BK').id"      # the first lesson of stage B that is not a booklet
ALL = "()=>Promise.all(['ins_well_done|luo','ins_try_again|luo','ins_book_done|luo'].map(k=>(%s)(k)))" % REC


def ins_log(page):
    return page.evaluate("()=>LOG.filter(x=>x.startsWith('ins_'))")


def test_both_lines_exist_in_english_without_dholuo(page):
    lines = {f[0]: f for f in keys_from_data()}
    assert lines['well_done'][2:] == ['Well done!', '']
    assert lines['try_again'][2:] == ['Try once more – you are getting it!', '']
    r = page.evaluate("()=>['ins_well_done','ins_try_again'].map(id=>[I(id).kind, I(id).en, I(id).luo])")
    assert r == [['ins', 'Well done!', ''], ['ins', 'Try once more – you are getting it!', '']]
    # the picture column takes a file that exists (the recorder shows it)
    assert page.evaluate("()=>['ins_well_done','ins_try_again'].every(id=>emo(I(id).pic).includes('<img'))")


def test_passed_lesson_plays_well_done_once_and_a_tap_stops_it(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(ALL)
    r = page.evaluate(FINISH, [page.evaluate(LES), 10]); page.wait_for_timeout(200)
    assert r['stars'] == 3 and not r['firstBook']
    assert ins_log(page) == ['ins_well_done|luo'] and page.evaluate("()=>LOG.filter(x=>x==='play').length") == 1
    assert 'Ber ahinya!' in page.inner_text('.res .tt')                       # the text stays as it is
    page.evaluate("()=>render()"); page.wait_for_timeout(200)                 # a re-render plays nothing again
    assert ins_log(page) == ['ins_well_done|luo']
    page.click('.res .stars'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[insNow, FAKE[0].paused]") == [None, True]


def test_not_passed_yet_plays_try_again_once(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(ALL)
    r = page.evaluate(FINISH, [page.evaluate(LES), 5]); page.wait_for_timeout(200)
    assert r['stars'] == 1
    assert ins_log(page) == ['ins_try_again|luo'] and page.evaluate("()=>LOG.filter(x=>x==='play').length") == 1
    t = page.inner_text('.res')
    assert 'Tem kendo' in t and 'Once more – you are getting it!' in t
    page.evaluate("()=>render()"); page.wait_for_timeout(200)
    assert ins_log(page) == ['ins_try_again|luo']


def test_first_passed_booklet_plays_only_its_own_line(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(ALL)
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert r['firstBook'] and ins_log(page) == ['ins_book_done|luo']
    assert page.evaluate("()=>LOG.filter(x=>x==='play').length") == 1
    page.evaluate("()=>{LOG.length=0}")                                       # passed again: the normal praise
    r = page.evaluate(FINISH, ['B_bk_b01', 10]); page.wait_for_timeout(200)
    assert not r['firstBook'] and ins_log(page) == ['ins_well_done|luo']


def test_without_recordings_nothing_plays(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY)
    page.evaluate(REC, 'ins_well_done|en')                                    # an English recording is not the home language
    for right in (10, 5):
        page.evaluate("()=>{LOG.length=0}")
        page.evaluate(FINISH, [page.evaluate(LES), right]); page.wait_for_timeout(200)
        log = page.evaluate("()=>LOG")
        assert ins_log(page) == [] and 'play' not in log and not any(x.startswith('tts:') for x in log), log
        assert page.evaluate("()=>insNow") is None


def test_learner_of_dholuo_hears_nothing(page):
    """#302 (decided by Philipp, 11 Dec 2026): the path English → Dholuo speaks no line by itself, with the device voice
    or with English recordings (before: “Well done!” once, #29)."""
    page.evaluate(KID, 'luo'); page.evaluate(SPY)
    for k in ['ins_well_done|en', 'ins_try_again|en']: page.evaluate(REC, k)
    les = page.evaluate("()=>PATH.find(x=>x.stage==='C').id")
    for right in (10, 5):
        page.evaluate("()=>{LOG.length=0}")
        page.evaluate(FINISH, [les, right]); page.wait_for_timeout(200)
        log = page.evaluate("()=>LOG")
        assert page.evaluate("()=>view") == 'res' and 'play' not in log and not any(x.startswith(('ins_', 'tts:')) for x in log), log
        assert page.evaluate("()=>insNow") is None


def test_reading_check_result_stays_silent(page):
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(ALL)
    page.evaluate("""()=>{const p=P(); p.checks=[{at:Date.now(), r:Object.fromEntries(CHECK_PARTS.map(x=>[x[0],{ok:5,n:10}]))}];
      save(); go('chkres',{pid:p.id})}""")
    page.wait_for_timeout(200)
    assert page.evaluate("()=>view") == 'chkres' and 'Erokamano' in page.inner_text('#app')
    assert ins_log(page) == [] and 'play' not in page.evaluate("()=>LOG")
