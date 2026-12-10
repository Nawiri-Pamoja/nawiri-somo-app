"""#248: after a right answer the screen goes on when the sound the answer started has ended (+ 0.3 s), never earlier than
the fixed time it had before (pick and first sound 1.5 s, sentence tiles 1.4 s, keyboard and true/false 1.3 s, find the
letter 0.7 s), at the latest `ANS_SND.max` (8 s) after the answer. Nothing played: as before. Two sounds in a row (Dholuo,
then English): both. Fake recordings and the play log as in test_instructions.py (`SPY`): a fake recording "plays" until
the test ends it, so a "2.5 s clip" is one the test ends 2.5 s after the answer. `exDone()` is wrapped to log 'next', so
the tests read the order of events (the clip ends, then the next screen) and only measure the gaps the issue names."""
import pytest
from test_instructions import SPY, REC, KID

WATCH = """()=>{const d=exDone; window.exDone=function(){LOG.push('next'); window.TNEXT=Date.now(); return d.apply(this, arguments)}}"""
# end the clip that plays now `ms` after the answer (TANS)
ENDAT = """(ms)=>new Promise(r=>{const a=FAKE[FAKE.length-1]; setTimeout(()=>{LOG.push('end'); window.TEND=Date.now(); if(a.onended) a.onended(); r()}, Math.max(0, TANS+ms-Date.now()))})"""
NEXT = "()=>LOG.includes('next')"
DUMMY = "{t:'meet', it:I('ani_cat')}"

# per place: the task(s), the recording the right answer plays (KEY), the time before #248 (MIN), the right answer (ANS,
# which sets TANS right before the tap that answers)
PLACES = {
    'pick': """()=>{const pool=['ani_goat','ani_cow','ani_chicken','ani_fish'].map(I); window.KEY='ani_goat|en'; window.MIN=1500;
      window.Q=[pk(pool[0],'a>p',pool,3), %s];
      window.ANS=()=>{TANS=Date.now(); X.pick(pickSt(cur()).opts.findIndex(o=>o.id==='ani_goat'))}}""" % DUMMY,
    'ch': """()=>{const T=firstSound('m',1)[0]; window.KEY=T.ans+'|luo'; window.MIN=1500; window.Q=[T, %s];
      window.ANS=()=>{TANS=Date.now(); X.ch(T.opts.findIndex(o=>o.id===T.ans))}}""" % DUMMY,
    'kb': """()=>{const w=decWords(LIT_SEQ,true).find(it=>{const t=LG(luoOf(it)); return t.length===3&&new Set(t).size===3});
      window.KEY=w.id+'|luo'; window.MIN=1300; window.Q=[{t:'kb', it:w, keys:LIT_SEQ}, %s];
      window.ANS=()=>{const g=LG(luoOf(w)); g.slice(0,-1).forEach(x=>X.kb(x)); TANS=Date.now(); X.kb(g[g.length-1])}}""" % DUMMY,
    'tf': """()=>{const T=tfLuo(1)[0]; window.KEY=T.sayIt.id+'|luo'; window.MIN=1300; window.Q=[T, %s];
      window.ANS=()=>{TANS=Date.now(); X.tf(T.truth)}}""" % DUMMY,
    'find': """()=>{const T=Object.assign(findEx('m',['a','m','o']),{lt:ltId('m')}); window.KEY=lsound('m').id+'|luo'; window.MIN=700; window.Q=[T, %s];
      window.ANS=()=>{const ix=T.cells.map((c,i)=>c==='m'?i:-1).filter(i=>i>=0); ix.slice(0,-1).forEach(i=>X.find(i)); TANS=Date.now(); X.find(ix[ix.length-1])}}""" % DUMMY,
    'arr': """()=>{const it=KIND.s.find(x=>x.en&&x.en.split(' ').length>=3&&new Set(bare(x.en)).size===bare(x.en).length); window.KEY=it.id+'|en'; window.MIN=1400; window.Q=[{t:'arr', it}, %s];
      window.ANS=()=>{const st=cur().st, u=st.parts.map(p=>st.tiles.indexOf(p)); u.slice(0,-1).forEach(k=>X.arrIn(k)); TANS=Date.now(); X.arrIn(u[u.length-1])}}""" % DUMMY,
}


HANG = "()=>{window.audioBlob=()=>new Promise(()=>{})}"   # the file of a recording never arrives (a connection that hangs)


def start(page, place, recorded=True, again=False, hang=False):
    if not again: page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(WATCH)   # SPY and WATCH once per page: they wrap
    page.evaluate(PLACES[place])
    if recorded: page.evaluate(REC, page.evaluate("()=>KEY"))
    else: page.evaluate("()=>{S.set.entts=false; S.set.sw=false}")               # no recording and no voice
    page.evaluate("()=>startSession({id:null,en:'Test'}, Q)"); page.wait_for_timeout(600)
    assert page.evaluate("()=>ses.i") == 0
    if hang: page.evaluate(HANG)
    page.evaluate("()=>{LOG.length=0; ANS()}")
    return page.evaluate("()=>MIN")


def answer_clip(page):
    """the answer started its recording (find: 0.25 s after the tap)"""
    page.wait_for_function("()=>LOG.includes('play')", timeout=3000)
    assert page.evaluate("()=>LOG.filter(x=>x.includes('|'))") == [page.evaluate("()=>KEY")]


def gaps(page):
    return page.evaluate("()=>({fromAnswer: TNEXT-TANS, fromEnd: window.TEND ? TNEXT-TEND : null})")


@pytest.mark.parametrize('place', list(PLACES))
def test_a_long_clip_is_played_to_its_end_then_the_next_screen(page, place):
    start(page, place)
    answer_clip(page)
    page.evaluate(ENDAT, 2500)
    page.wait_for_function(NEXT, timeout=3000)
    log = page.evaluate("()=>LOG")
    assert log.index('end') < log.index('next'), log                            # the clip ends, then the next screen
    g = gaps(page)
    assert 280 <= g['fromEnd'] <= 1000, g                                        # within 1 s after the end (0.3 s after it)
    page.wait_for_function("()=>ses && ses.i===1 && cur().t==='meet'")
    page.evaluate("()=>quitSession()")


@pytest.mark.parametrize('place', list(PLACES))
def test_a_recording_that_never_arrives_goes_on_after_the_same_time_as_before(page, place):
    """Found by the review of #248: the entry has a recording, but its file is still loading and never comes. No sound
    has begun by the old fixed time, so the screen goes on then, as before #248; it waited 8 s in silence."""
    mn = start(page, place, hang=True)
    page.wait_for_function(NEXT, timeout=4000)
    assert 'play' not in page.evaluate("()=>LOG")
    assert mn - 20 <= gaps(page)['fromAnswer'] <= mn + 700, gaps(page)
    page.evaluate("()=>quitSession()")


@pytest.mark.parametrize('place', list(PLACES))
def test_a_short_clip_goes_on_after_the_same_time_as_before(page, place):
    mn = start(page, place)
    answer_clip(page)
    page.evaluate(ENDAT, 500)
    page.wait_for_function(NEXT, timeout=3000)
    log = page.evaluate("()=>LOG")
    assert log.index('end') < log.index('next'), log
    g = gaps(page)
    # never earlier than before; find the letter: its sound starts 0.25 s after the tap, so 0.25 + 0.5 + 0.3 s
    assert mn - 20 <= g['fromAnswer'] <= max(mn, 1050) + 700, g
    page.evaluate("()=>quitSession()")


@pytest.mark.parametrize('place', list(PLACES))
def test_nothing_played_goes_on_as_before(page, place):
    mn = start(page, place, recorded=False)
    page.wait_for_function(NEXT, timeout=3000)
    assert 'play' not in page.evaluate("()=>LOG")
    assert not any(x.startswith('tts:') for x in page.evaluate("()=>LOG"))
    g = gaps(page)
    assert mn - 20 <= g['fromAnswer'] <= mn + 700, g
    page.evaluate("()=>quitSession()")


@pytest.mark.parametrize('place', list(PLACES))
def test_a_clip_that_never_ends_goes_on_after_the_limit(page, place):
    assert page.evaluate("()=>ANS_SND.max") == 8000
    page.evaluate("()=>{ANS_SND.max=2400}")                                     # shortened for the test (not 8 s)
    start(page, place)
    answer_clip(page)
    page.wait_for_function(NEXT, timeout=4000)
    log = page.evaluate("()=>LOG")
    assert 'end' not in log, log
    g = gaps(page)
    assert 2380 <= g['fromAnswer'] <= 2400 + 700, g
    page.evaluate("()=>quitSession()")


def test_two_sounds_in_a_row_are_waited_for(page):
    """counting (ch 'count'): the Dholuo number, then the English one (sayBoth); the screen waits for both"""
    page.evaluate(KID, 'en'); page.evaluate(SPY); page.evaluate(WATCH)
    for k in ['num_two|luo', 'num_two|en']: page.evaluate(REC, k)
    page.evaluate("""()=>startSession({id:null,en:'Test'}, [{t:'ch', kind:'count', prompt:'<div class="cnt">2</div>',
      opts:[{v:'2',h:'2'},{v:'3',h:'3'}], ans:'2', num:2}, %s])""" % DUMMY)
    page.wait_for_timeout(400)
    page.evaluate("()=>{LOG.length=0; TANS=Date.now(); X.ch(0)}")
    page.wait_for_function("()=>LOG.includes('play')")
    page.evaluate(ENDAT, 1200)                                                     # the Dholuo word ends after 1.2 s
    page.wait_for_function("()=>LOG.filter(x=>x==='play').length===2", timeout=3000)
    assert 'next' not in page.evaluate("()=>LOG")                                  # 1.5 s are over, the English word plays
    page.evaluate(ENDAT, 3000)                                                     # it ends 3 s after the answer
    page.wait_for_function(NEXT, timeout=3000)
    log = page.evaluate("()=>LOG")
    assert log[:log.index('next') + 1] == ['num_two|luo', 'play', 'end', 'num_two|en', 'play', 'end', 'next'], log
    assert 280 <= gaps(page)['fromEnd'] <= 1000
    page.evaluate("()=>quitSession()")


def test_a_newer_sound_ends_the_wait_an_old_screen_never_goes_on(page):
    """a tap on 🔊 while the answer's clip plays: the screen goes on shortly after (not after 8 s); a lesson left while
    the screen waits never goes on because of the old timer"""
    start(page, 'pick')
    answer_clip(page)
    page.wait_for_timeout(1800)
    assert 'next' not in page.evaluate("()=>LOG")
    page.evaluate("()=>{window.TEND=Date.now(); LOG.push('tap')}"); page.click('#exb .bigspk')
    page.wait_for_function(NEXT, timeout=3000)
    assert 280 <= gaps(page)['fromEnd'] <= 1000, gaps(page)
    page.evaluate("()=>quitSession()")
    # left while waiting: nothing goes on, no error
    start(page, 'pick', again=True)
    answer_clip(page)
    page.evaluate("()=>{ANS_SND.max=1700; quitSession()}")
    page.wait_for_timeout(2300)
    assert 'next' not in page.evaluate("()=>LOG") and page.evaluate("()=>ses") is None
