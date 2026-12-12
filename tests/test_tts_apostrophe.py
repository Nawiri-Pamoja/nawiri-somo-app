"""#300: the English device voice said “Achieng apostrophe has a small goat”. cleanEn() (app_core.js), the text both
English callers of tts() hand to the voice, leaves out an apostrophe (' or ’) that does not stand between two letters
and one that follows ng; English short forms keep theirs. What is shown and stored keeps the apostrophe, and the Swahili
voice that reads Dholuo is unchanged. No real voice is needed: the utterance is replaced and its text is read."""
import re

# what the device voice is given: SpeechSynthesisUtterance and speechSynthesis.speak replaced, nothing is spoken
SPY = """()=>{window.SAID=[]; window.SpeechSynthesisUtterance=function(t){this.text=t};
  speechSynthesis.speak=u=>{SAID.push(u.text); setTimeout(()=>u.onend&&u.onend(),10)}}"""
NOT_BETWEEN = re.compile(r"(?<![^\W\d_])['’]|['’](?![^\W\d_])")   # an apostrophe without a letter on both sides


def said(page, js, *a):
    page.evaluate(SPY); page.evaluate(js, *a); page.wait_for_timeout(100)
    return page.evaluate("()=>SAID")


def test_the_name_with_ng_apostrophe_is_spoken_without_it(page):
    assert page.evaluate("()=>I('bk_b27_0').en") == "Achieng' has a small goat."
    assert said(page, "()=>{spk++; return sayEn(I('bk_b27_0'))}") == ['Achieng has a small goat.']   # failed before #300
    assert said(page, "()=>{spk++; return sayEn(null, 'Achieng’ has a small goat.')}") == ['Achieng has a small goat.']
    # the spoken instructions use the same cleanEn()
    assert said(page, "()=>insPlay([[{id:'x_none', en:\"Ochieng' and Chieng’ play.\"}, ['en']]])") == ['Ochieng and Chieng play.']


def test_which_apostrophes_go_and_which_stay(page):
    cases = {
        "ng'a": 'nga', "Ng'wonna": 'Ngwonna', "ang’wen": 'angwen', "NG'A": 'NGA',      # after ng, also between letters
        "What's this?": "What's this?", "the elephant's ear": "the elephant's ear",      # English short forms stay
        "don't": "don't", "I'm": "I'm", "I don’t know him": "I don’t know him",
        "'home'": 'home', "’home’ and 'it's'": "home and it's", "' alone": ' alone',  # not between two letters
        "‘home’": 'home', "o'clock": "o'clock", "José's": "José's",                      # an opening mark goes too; letters with accents count
        "the girls' book": 'the girls book', "Achieng'.": 'Achieng.',
    }
    got = page.evaluate("(xs)=>xs.map(cleanEn)", list(cases))
    assert dict(zip(cases, got)) == cases
    assert page.evaluate("()=>cleanEn('to go (went) / to run…')") == 'to go , went, to run'   # the old rules as before


def test_the_booklet_still_shows_the_apostrophe(page):
    page.evaluate("""()=>{S.profiles=[{id:'p1',av:'🦁',name:'Kid',dir:'en',start:'A',seeds:0,stars:{},prog:{}}];S.cur='p1';save();
      const u=PATH.find(x=>x.kind==='BK'&&x.ids.includes('bk_b27_0')); startSession(u,[{t:'book',u}])}""")
    page.wait_for_timeout(300)
    assert "Achieng' has a small goat." in page.locator('#exb .story .nt2.en').all_inner_texts()
    assert page.evaluate("()=>I('bk_b27_0').en") == "Achieng' has a small goat."      # nothing stored changed
    page.evaluate("()=>quitSession()")


def test_the_swahili_voice_for_dholuo_is_unchanged(page):
    page.evaluate("()=>{V.sw={lang:'sw-KE'}; S.set.sw=true}")
    assert said(page, "()=>{spk++; return sayLuo(I('bk_b27_0'))}") == ["Achieng' nigi diel matin."]


def test_no_english_text_of_the_course_keeps_an_apostrophe_the_voice_would_read(page):
    texts = page.evaluate("()=>Object.values(ITEMS).filter(it=>typeof it.en==='string' && /['’]/.test(it.en)).map(it=>[it.id, it.en, cleanEn(it.en)])")
    assert 'bk_b27_0' in [t[0] for t in texts]                                            # the data is read
    bad = [(i, en, c) for i, en, c in texts if NOT_BETWEEN.search(c) or re.search(r"ng['’]", c, re.I)]
    assert bad == [], bad[:10]


def test_no_pattern_in_the_app_needs_a_look_behind():
    """From the review of #300: the first version used (?<!…) and (?<=…). A browser that cannot read a look-behind (Safari
    before 16.4) refuses the whole script, and the app is one script: a blank page instead of a voice that says
    "apostrophe". Keep them out of the sources (HANDOVER section 7)."""
    import pathlib
    src = pathlib.Path(__file__).resolve().parents[1] / 'src'
    found = [f'{f.name}:{n}' for f in sorted(src.glob('*.js')) for n, line in enumerate(f.read_text(encoding='utf-8').split('\n'), 1)
             if '(?<=' in line or '(?<!' in line]
    assert found == [], found
