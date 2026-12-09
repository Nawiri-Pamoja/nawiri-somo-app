"""Issue #160: in a letter lesson, "hear a syllable, tap it" (pick, mode la>n) offers only syllables made of letters the
child already knows – never filled up with other syllables (lesson m: only *ma* → no such task; lesson o: *ma* / *mo*).
Issue #169: lesson o, whose letter has one syllable only, asks *mo* and then *ma*, not *mo* twice.
And leaving a letter introduction before its key word is said (1.8 s) leaves no error in the console."""

KID = """()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur='p1';save()}"""
SYL = """()=>KIND.syl.forEach(s=>haveLocal.add(s.id+'|luo'))"""   # faked syllable recordings: canSyl() is true
# every la>n task of a lesson, with the Dholuo of its choices (as startSession() sees them) and the letters it knows
TASKS = """(id)=>{const u=PATH.find(x=>x.id===id); return letterSession(u).filter(ex=>ex.t==='pick'&&ex.mode==='la>n')
  .map(ex=>({it:luoOf(ex.it), opts:pickSt(ex).opts.map(luoOf), gs:pickSt(ex).opts.map(o=>LG(luoOf(o)))}))}"""


def test_syllable_choices_only_use_letters_taught(page):
    page.evaluate(KID); page.evaluate(SYL)
    assert page.evaluate("()=>canSyl()")
    units = page.evaluate("()=>PATH.filter(u=>u.kind==='LT'&&u.stage==='B').map(u=>[u.id,u.known])")
    assert len(units) > 20, units
    bad, seen = [], 0
    for uid, known in units:
        k = set(known) | {"'"}
        for _ in range(10):
            for t in page.evaluate(TASKS, uid):
                seen += 1
                if len(t['opts']) < 2 or t['it'] not in t['opts'] or any(g not in k for gs in t['gs'] for g in gs):
                    bad.append((uid, t['it'], t['opts']))
    assert seen > 100, seen
    assert bad == [], bad[:10]


def test_lesson_m_has_no_syllable_choice_and_lesson_o_has_ma_mo(page):
    page.evaluate(KID); page.evaluate(SYL)
    for _ in range(10):
        assert page.evaluate(TASKS, 'B_l_m') == []
        # the blend task (m ? a) stays
        assert page.evaluate("()=>letterSession(PATH.find(x=>x.id==='B_l_m')).some(ex=>ex.t==='blend')")
        o = page.evaluate(TASKS, 'B_l_o')
        # #169: first the syllable with the new letter, then the other one – never *mo* twice with the same two cards
        assert [t['it'] for t in o] == ['mo', 'ma'] and all(sorted(t['opts']) == ['ma', 'mo'] for t in o), o


def test_every_other_lesson_asks_syllables_with_its_own_letter(page):
    """#169 changes lesson o only: everywhere else each "hear a syllable" task asks a syllable with the lesson's letter."""
    page.evaluate(KID); page.evaluate(SYL)
    units = page.evaluate("()=>PATH.filter(u=>u.kind==='LT'&&u.stage==='B'&&u.id!=='B_l_o').map(u=>[u.id,u.l])")
    assert len(units) > 20, units
    bad, seen = [], 0
    for uid, l in units:
        for _ in range(5):
            for t in page.evaluate(TASKS, uid):
                seen += 1
                if l not in t['it']: bad.append((uid, l, t['it']))
    assert seen > 100, seen
    assert bad == [], bad[:10]


def test_leaving_a_letter_introduction_early_leaves_no_error(page):
    page.evaluate(KID)
    page.evaluate("()=>{const u=PATH.find(x=>x.id==='B_l_m'); startSession(u, sessionFor(u))}")
    page.wait_for_timeout(200)
    assert page.evaluate("()=>view==='ses' && cur().t==='lintro' && !!I(KEYW[cur().l])")
    page.evaluate("()=>quitSession()")
    page.wait_for_timeout(2200)
    assert page.errors == [], page.errors


def test_the_letter_button_of_a_consonant_speaks_the_letter(page):
    """#257: the first sound button of a letter introduction is the letter itself. For a consonant there is no syllable
    entry (`syl_m`), and the tap raised a JavaScript error and played nothing, in every consonant's lesson."""
    page.evaluate(KID)
    for l in ('m', "ng'", 'a'):
        page.evaluate("(l)=>{const u=PATH.find(x=>x.kind==='LT'&&x.l===l); startSession(u, sessionFor(u))}", l)
        page.wait_for_timeout(200)
        assert page.evaluate("()=>view==='ses' && cur().t==='lintro'")
        # with a recording of the letter's sound: the tap plays that entry
        want = page.evaluate("""(l)=>{const id=I('syl_'+slug(l))?'syl_'+slug(l):ltId(l); haveLocal.add(id+'|luo'); window._said=[];
          const o=sayLuo; window.sayLuo=it=>{window._said.push(it.id); return Promise.resolve(true)}; window._o=o; return id}""", l)
        page.click('#exb .syls .syl >> nth=0'); page.wait_for_timeout(100)
        assert page.evaluate("()=>window._said") == [want], (l, want)
        # without one: the hint for helpers, as for a syllable
        page.evaluate("(id)=>{haveLocal.delete(id+'|luo'); window._said=[]; $('toast').style.display='none'}", want)
        page.click('#exb .syls .syl >> nth=0'); page.wait_for_timeout(100)
        if not page.evaluate("(id)=>canLuo(I(id))", want):
            assert page.evaluate("()=>window._said") == [] and 'No Dholuo voice yet' in page.evaluate("()=>$('toast').textContent")
        page.evaluate("()=>{window.sayLuo=window._o; quitSession()}")
        assert page.errors == [], (l, page.errors)

