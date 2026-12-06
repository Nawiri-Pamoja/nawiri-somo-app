"""Issue #63: seeds per finished lesson (effort, not accuracy), the first-time bonus, the 💧 "you kept going" bonus
(not for guessing) and no streak (🔥) anywhere."""
import pytest

# Plays one words lesson. mode: 'right' / 'wrong' = every answer; 'kept' = only the first graded answer wrong, its re-ask right.
PLAY = """(mode)=>{const u=PATH.find(x=>x.kind==='W'); startSession(u,sessionFor(u)); let g=0, missed=false;
  while(view==='ses'&&g++<300){const ex=cur(), graded=!['meet','say'].includes(ex.t);
    let ok=mode==='right'||!graded; if(mode==='kept'&&graded){ ok=missed; missed=true; }
    exDone(ok, graded?undefined:false);}
  return {gain:ses.res.gain, kept:ses.res.kept, seeds:P().seeds, stars:ses.res.stars}}"""

# A child who taps the choices wrong at once (guess) or after thinking (slow); one tile task is wrong and then right.
TAPS = """(slow)=>{ctx={av:'🦁'};mkP('en','C');const u=PATH.find(x=>x.kind==='W'); startSession(u,sessionFor(u)); let g=0, other=false;
  while(view==='ses'&&g++<300){const ex=cur();
    if(ex.t==='pick'){ if(slow) ses.t0=Date.now()-2000; const st=ex.st, w=st.opts.findIndex(o=>val(o,st.b)!==val(ex.it,st.b)); X.pick(w); exDone(false); }
    else if(['meet','say'].includes(ex.t)) exDone(true,false);
    else if(!other&&!ex.re){ other=true; exDone(false); }
    else exDone(true);}
  return {gain:ses.res.gain, kept:ses.res.kept, fast:ses.fast}}"""


def test_seeds_per_lesson_do_not_depend_on_right_answers(page):
    page.evaluate("()=>{ctx={av:'🦁'};mkP('en','C')}"); a = page.evaluate(PLAY, 'right')
    page.evaluate("()=>{ctx={av:'🐸'};mkP('en','C')}"); b = page.evaluate(PLAY, 'wrong')
    assert a['stars'] == 3 and b['stars'] == 1                       # stars still measure accuracy
    s = page.evaluate("()=>[SEEDS.lesson, SEEDS.first]")
    assert a['gain'] == b['gain'] == s[0] + s[1] and a['seeds'] == b['seeds'] == s[0] + s[1]
    assert a['kept'] == 0 and b['kept'] == 0                          # wrong twice is no "kept going"


def test_first_time_bonus_only_once(page):
    page.evaluate("()=>{ctx={av:'🦁'};mkP('en','C')}")
    one, two = page.evaluate(PLAY, 'right'), page.evaluate(PLAY, 'right')
    assert one['gain'] == 15 and two['gain'] == 10 and two['seeds'] == 25
    rev = page.evaluate("()=>{const p=P();Object.keys(p.prog).forEach(k=>p.prog[k].d=0);startReview();let g=0;while(view==='ses'&&g++<100)exDone(true);return ses.res.gain}")
    assert rev == 10                                                   # 🔁 review: a finished lesson, never "first"


def test_kept_going_bonus(page):
    page.evaluate("()=>{ctx={av:'🦁'};mkP('en','C')}")
    r = page.evaluate(PLAY, 'kept')
    assert r['kept'] == 1 and r['gain'] == 15 and r['seeds'] == 16
    t = page.inner_text('.res')
    assert '💧 +1' in t and '+15 🌱' in t
    page.click('.res .kept'); page.wait_for_timeout(100); assert 'kept going' in page.inner_text('#tip')
    # no 💧 line when there is no bonus
    page.evaluate(PLAY, 'right'); assert page.locator('.res .kept').count() == 0


def test_no_kept_going_bonus_for_guessing(page):
    slow = page.evaluate(TAPS, True)
    guess = page.evaluate(TAPS, False)
    assert slow['fast'] == 0 and slow['kept'] >= 1
    assert guess['fast'] > 0 and guess['kept'] == 0 and guess['gain'] == 15          # never a penalty


def test_games_pay_a_little(page):
    assert page.evaluate("()=>[SEEDS.game, SEEDS.duel]") == [5, 5]


@pytest.mark.xfail(strict=True, reason='#39: the path grew from 256 to 335 lessons with the split lessons (#34); SEEDS are '
                   'tuned later on the final structure (after #134), so the last plant stage now comes before the end')
def test_plant_stages_come_at_a_steady_rhythm(page):
    r = page.evaluate("()=>[PLANT.map(x=>x[0]), PATH.length, SEEDS.lesson + SEEDS.first]")
    assert 8 <= r[0][1] / r[2] <= 10, r                                # the first sprout after about 9 lessons (#63 follow-up)
    steps = [b - a for a, b in zip(r[0][1:], r[0][2:])]
    assert len(set(steps)) == 1                                        # then the same distance between all stages
    lessons = steps[0] / r[2]
    assert r[1] / 8 < lessons < r[1] / 5, (lessons, r)                 # spread over the whole path


def test_no_streak_anywhere(page):
    page.evaluate("()=>{ctx={av:'🦁'};mkP('en','C')}")
    page.evaluate(PLAY, 'kept')
    texts = [page.inner_text('body')]                                  # result screen
    for v in ['home', 'me', 'games']:
        page.evaluate("(v)=>go(v)", v); page.wait_for_timeout(100); texts.append(page.inner_text('body'))
    page.evaluate("()=>{helper=true;go('helper')}"); page.wait_for_timeout(100); texts.append(page.inner_text('body'))
    page.evaluate("()=>go('legend')"); page.wait_for_timeout(100); texts.append(page.inner_text('body'))
    tips = page.evaluate("()=>{const p=P();return ['stars','known','lessons','day','seeds','kept'].concat(badges(p).map((b,i)=>'b'+i)).map(k=>JSON.stringify(tipText(k,p)))}")
    for t in texts + tips:
        assert '🔥' not in t and 'in a row' not in t and 'streak' not in t.lower(), t
    p = page.evaluate("()=>Object.keys(P())")
    assert 'streak' not in p and 'best' not in p
    assert page.evaluate("()=>typeof streakNow") == 'undefined'
