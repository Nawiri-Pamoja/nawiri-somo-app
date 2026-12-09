"""#226: some keyboards write ’ (U+2019), ‘, ʼ, ` or ´ where a person types the apostrophe of ng'. What is typed into a
   typing task, the word search and a helper's Dholuo (correction, new word, the super-helper's “Correct is:”) has these
   five turned into ' by apos(); notes, English and texts already stored stay as they are. LG() is unchanged."""
import json
from conftest import open_page

LUO = "()=>{go('newp');ctx.av='🦁';ctx.name='Ann';mkP('luo','C')}"
HELPER = "()=>{S.helper={name:'Mary',ok:true};save();helper=true;go('helper')}"
TYPE = """()=>{const u=PATH.find(x=>x.kind==='T'&&x.ids.includes('tech_password'));
  startSession(u,[{t:'type',it:I('tech_password')},{t:'type',it:I('tech_password')}])}"""

def typed(pg, text):
    """Types the answer into the typing task's field and presses Enter; returns (right, graded, tasks, index)."""
    pg.fill('#tin', text); pg.press('#tin', 'Enter'); pg.wait_for_timeout(150)
    return pg.evaluate("()=>[ses.right, ses.graded, ses.q.length, ses.i]")

def test_apos_changes_exactly_five_characters(page):
    assert page.evaluate("()=>apos('’‘ʼ`´')") == "'" * 5
    assert page.evaluate("()=>apos(\"dhiang' “ok” ‛x′ ˈy ꞌz\")") == "dhiang' “ok” ‛x′ ˈy ꞌz"     # look-alikes that are not in the list stay

def test_typing_task_accepts_the_typographic_apostrophe(page):
    page.evaluate(LUO); page.evaluate(TYPE); page.wait_for_timeout(200)
    assert page.evaluate("()=>tText(I('tech_password'))") == "wach maling'ling'"
    for ans in ['wach maling’ling’', 'wach malingʼlingʼ', 'Wach maling`ling´ ']:
        page.evaluate(TYPE); page.wait_for_timeout(200)
        assert typed(page, ans) == [1, 1, 2, 1], ans               # right at the first try, no re-ask
    page.evaluate(TYPE); page.wait_for_timeout(200)
    assert typed(page, 'wach maling ling') == [0, 0, 2, 0]         # still wrong: the field shakes, the task stays
    assert typed(page, 'wach malingling') == [0, 0, 2, 0]          # second try: the answer is shown
    assert page.evaluate("()=>ses.q[0].st.show") is True

def test_word_search_finds_the_same_with_either_apostrophe(page):
    page.evaluate(HELPER); page.evaluate("()=>go('dict',{from:'helper'})"); page.wait_for_timeout(200)
    def found(q):
        page.fill('#dq', q); page.wait_for_timeout(100)
        return page.locator('#dl .dr .dt b').all_inner_texts()
    plain = found("dhiang'")
    assert len(plain) >= 3 and 'cow' in plain
    for q in ['dhiang’', 'dhiangʼ', 'DHIANG‘']: assert found(q) == plain, q

def test_word_search_finds_a_stored_text_that_holds_the_typographic_apostrophe(page):
    """English stays as typed, and an old correction may hold ’: the search compares both sides through apos(),
       so the keyboard that wrote the ’ also finds it again (found by the review of #226)."""
    page.evaluate(HELPER)
    page.evaluate("()=>{openAdd();$('aen').value='I don’t know him';$('aluo').value='ok ang’eye';saveAdd()}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.added.at(-1).en, S.added.at(-1).luo]") == ['I don’t know him', "ok ang'eye"]
    page.evaluate("()=>{S.edits.ani_cow={luo:'dhiang’',status:'corrected',note:'',at:100,by:'Mary'};save();go('dict',{from:'helper'})}"); page.wait_for_timeout(200)
    def found(q):
        page.fill('#dq', q); page.wait_for_timeout(100)
        return page.locator('#dl .dr .dt b').all_inner_texts()
    for q in ['don’t know him', "don't know him", 'DON‘T KNOW']: assert found(q) == ['I don’t know him'], q
    plain = found("dhiang'")
    assert 'cow' in plain and len(plain) >= 3
    for q in ['dhiang’', 'dhiangʼ']: assert found(q) == plain, q
    assert page.evaluate("()=>[S.edits.ani_cow.luo, S.added.at(-1).en]") == ['dhiang’', 'I don’t know him']      # nothing stored is rewritten

def test_helpers_dholuo_is_stored_with_the_apostrophe(page):
    page.evaluate(HELPER); page.wait_for_timeout(200)
    # retyping the same word with ’ is no correction
    page.evaluate("()=>{openEdit('ani_cow');$('eluo').value='dhiang’';saveEdit()}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.edits.ani_cow") is None
    assert page.evaluate("()=>LG(luoOf(I('ani_cow')))") == ['dh', 'i', 'a', "ng'"]
    # the same word with ’ and a note: only the note, as typed
    page.evaluate("()=>{openEdit('ani_cow');$('eluo').value='dhiang’';$('enote').value='we say dhiang’ here';saveEdit()}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.edits.ani_cow, S.notes.map(n=>[n.id,n.text])]") == [None, [['ani_cow', 'we say dhiang’ here']]]
    # another Dholuo typed with ’: stored with ', the note as typed
    page.evaluate("()=>{openEdit('ani_cow');$('eluo').value='dhiang’ maber?';$('enote').value='it’s fine';saveEdit()}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.edits.ani_cow.luo, S.edits.ani_cow.status, S.edits.ani_cow.note]") == ["dhiang' maber?", 'corrected', 'it’s fine']
    assert json.loads(page.evaluate("()=>localStorage.getItem('np2')"))['edits']['ani_cow']['luo'] == "dhiang' maber?"
    # a new word: the Dholuo with ', the English as typed
    page.evaluate("()=>{openAdd();$('aen').value='four’s';$('aluo').value='angʼwen?';saveAdd()}"); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.added.at(-1).en, S.added.at(-1).luo]") == ['four’s', "ang'wen?"]
    assert page.evaluate("()=>LG(luoOf(I('own_' + slug('four’s'))))") == ['a', "ng'", 'w', 'e', 'n']

def test_super_helpers_correct_is_stored_with_the_apostrophe(page):
    page.evaluate("""()=>{S.sup={key:'x',name:'A',langs:['luo'],pin:pinHash('2580')};S.rev.ans={};helper=true;
      REVQ=[{q:'edit:ani_cow',kind:'edit',lang:'luo',id:'ani_cow',now:'',opts:[{c:'cccccccccccc',by:'Helper 1',at:5,luo:'dhiang'}]}];go('rev',{})}""")
    page.wait_for_timeout(200)
    page.evaluate("()=>{ctx.q='edit:ani_cow';ctx.ql='luo';ctx.fix=true;render()}"); page.wait_for_timeout(100)
    page.fill('#rfix', 'dhiang´'); page.press('#rfix', 'Enter'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.rev.ans.cccccccccccc.a, S.rev.ans.cccccccccccc.v]") == ['fix', "dhiang'"]

def test_old_stored_texts_with_the_typographic_apostrophe_load_unchanged(browser, app_url):
    c, pg = open_page(browser, app_url)
    pg.evaluate("""()=>{save();const s=JSON.parse(localStorage.getItem('np2'));
      s.edits={ani_cow:{luo:'dhiang’',status:'corrected',note:'',at:100,by:'Mary'}};
      s.added=[{en:'four cows',luo:'dhok ang’wen',pic:'',at:101,by:'Mary'}];
      localStorage.setItem('np2',JSON.stringify(s))}""")
    pg.reload(); pg.wait_for_timeout(600)
    assert pg.evaluate("()=>[S.edits.ani_cow.luo, S.added[0].luo, I('own_' + slug('four cows')).luo]") == ['dhiang’', 'dhok ang’wen', 'dhok ang’wen']
    pg.evaluate(HELPER); pg.evaluate("()=>go('dict',{from:'helper'})"); pg.wait_for_timeout(200)
    pg.fill('#dq', 'four cows'); pg.wait_for_timeout(100)
    assert pg.locator('#dl .dr').count() == 1
    assert json.loads(pg.evaluate("()=>localStorage.getItem('np2')"))['edits']['ani_cow']['luo'] == 'dhiang’'
    assert pg.errors == [], pg.errors; c.close()
