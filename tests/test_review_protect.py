"""Issue #148: protection of reviewers (from #143 A2a). In the review list nothing plays by itself, every item has
🚩 “Not OK – to the admin” (every suggestion answered `fwd`), notes are folded until tapped, and the admin can only
remove a forwarded edit, word or recording. The recorder's own listen-back (#136) is tested in test_recording_week.py."""

# a fake Audio element: counts what plays, independent of timing and of the browser's autoplay rules
SPY = """()=>{window.FA=[];window.Audio=class{constructor(u){this.src=u;this.paused=true;FA.push(this)}
  play(){this.paused=false;return Promise.resolve()} pause(){this.paused=true}}}"""
SUP = """(langs)=>{S.sup={key:'x',name:'Achieng',langs,pin:'p'};S.rev={ans:{},sent:{}};helper=true;save()}"""
ITEMS = """()=>[
  {q:'note:ani_cat|d1|5',kind:'note',lang:'luo',id:'ani_cat',opts:[{c:'aaaaaaaaaaa1',by:'Prankster',at:5,text:'a rude note'}]},
  {q:'edit:ani_dog',kind:'edit',lang:'luo',id:'ani_dog',now:'',opts:[{c:'bbbbbbbbbbb1',by:'Mary',at:5,luo:'guok 1'},{c:'bbbbbbbbbbb2',by:'Otieno',at:6,luo:'guok 2'}]},
  {q:'word:mango juice',kind:'word',lang:'luo',id:'',opts:[{c:'ccccccccccc1',by:'Mary',at:5,en:'mango juice',luo:'a joke',pic:'🥭'}]},
  {q:'audio:ani_cow|luo',kind:'audio',lang:'luo',id:'ani_cow',now:false,opts:[{c:'ddddddddddd1',by:'Mary',at:5,url:'review/audio/x.webm'},{c:'ddddddddddd2',by:'Otieno',at:6,url:'review/audio/y.webm'}]}]"""


def test_an_audio_item_plays_only_after_a_tap(page):
    page.evaluate(SPY); page.evaluate(SUP, ['luo'])
    page.evaluate("(it)=>{REVQ=[it];go('rev',{})}", page.evaluate(ITEMS)[3]); page.wait_for_timeout(800)
    assert 'Several recordings' in page.inner_text('#app') and page.evaluate("()=>FA.length") == 0   # no autoplay
    page.click('#app .ropt .bigspk >> nth=1'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[FA.length, FA[0].src, FA[0].paused]") == [1, 'review/audio/y.webm', False]


def test_not_ok_on_every_item_answers_every_suggestion_and_can_be_undone(page):
    page.evaluate(SPY); page.evaluate(SUP, ['luo'])
    page.evaluate("(q)=>{REVQ=q;go('rev',{})}", page.evaluate(ITEMS)); page.wait_for_timeout(200)
    expect = [('note', ['aaaaaaaaaaa1']), ('edit', ['bbbbbbbbbbb1', 'bbbbbbbbbbb2']), ('word', ['ccccccccccc1']), ('audio', ['ddddddddddd1', 'ddddddddddd2'])]
    for n, (kind, cs) in enumerate(expect):
        assert page.evaluate("()=>openItems()[0].kind") == kind
        assert page.locator('#app button.btn.alt:has-text("🚩 Not OK – to the admin")').count() == 1, kind
        if kind == 'note': assert 'a rude note' not in page.inner_text('#app')                      # 🚩 without reading it
        page.click('text=🚩 Not OK – to the admin'); page.wait_for_timeout(100)
        assert page.evaluate("(cs)=>cs.map(c=>S.rev.ans[c]&&S.rev.ans[c].a)", cs) == ['fwd'] * len(cs), kind
        assert page.evaluate("()=>openItems().length") == 3 - n                                        # it left the list
        assert page.evaluate("()=>$('toast').textContent").startswith('🚩 Goes to the admin')
    assert 'All checked' in page.inner_text('#app') and page.evaluate("()=>FA.length") == 0
    page.click('text=↶ undo'); page.wait_for_timeout(100)                                             # the recording comes back
    assert page.evaluate("()=>[openItems().length, openItems()[0].kind, S.rev.ans.ddddddddddd1]") == [1, 'audio', None]
    page.click('text=🚩 Not OK – to the admin'); page.wait_for_timeout(100)
    page.evaluate("()=>go('outbox')"); page.wait_for_timeout(400)
    t = page.inner_text('#app'); assert t.count('passed on to the admin') == 6 and '🚩' in t


def test_a_note_is_folded_until_tapped(page):
    page.evaluate(SUP, ['luo'])
    page.evaluate("(it)=>{REVQ=[it];go('rev',{})}", page.evaluate(ITEMS)[0]); page.wait_for_timeout(200)
    t = page.inner_text('#app')
    assert '💬 A note from a helper – tap to read' in t and 'a rude note' not in t and 'Prankster' not in t
    assert all(b in t for b in ['✓ Done', '✗ Dismiss', '🚩 Not OK – to the admin', 'Later ›']) and 'or not OK? 🚩 to the admin' in t
    page.click('text=tap to read'); page.wait_for_timeout(100)
    t = page.inner_text('#app'); assert 'a rude note' in t and 'Prankster' in t and 'tap to read' not in t


def test_the_admin_can_only_remove_a_forwarded_recording(page):
    page.evaluate(SPY); page.evaluate(SUP, ['en', 'admin'])
    page.evaluate("""()=>{REVQ=[{q:'audio:ani_cow|luo',kind:'audio',lang:'admin',id:'ani_cow',now:false,
      opts:[{c:'ddddddddddd1',by:'Mary',at:5,fwd:'Achieng',url:'review/audio/x.webm'}]}];go('rev',{})}"""); page.wait_for_timeout(600)
    t = page.inner_text('#app')
    assert 'Admin' in t and 'Passed on as not OK.' in t and '✗ Remove' in t and 'Later ›' in t
    assert '✓' not in t and '✎' not in t and '🚩' not in t and page.evaluate("()=>FA.length") == 0
    assert page.evaluate("()=>luoOf(I('ani_cow'))") in t                                              # the Dholuo text it was recorded for
    page.click('#app .ropt .bigspk'); page.wait_for_timeout(100); assert page.evaluate("()=>FA.length") == 1
    page.click('text=✗ Remove'); page.wait_for_timeout(100)
    assert page.evaluate("()=>S.rev.ans.ddddddddddd1.a") == 'no' and 'All checked' in page.inner_text('#app')


def test_the_admin_sees_a_forwarded_edit_without_approve_buttons(page):
    page.evaluate(SUP, ['en', 'admin'])
    page.evaluate("""()=>{REVQ=[{q:'edit:ani_dog',kind:'edit',lang:'admin',id:'ani_dog',now:'',opts:[{c:'bbbbbbbbbbb1',by:'Mary',at:5,fwd:'Achieng',luo:'rude word'}]}];
      ctx.fix=true;go('rev',{})}"""); page.wait_for_timeout(200)
    t = page.inner_text('#app'); assert 'rude word' in t and '✗ Remove' in t and 'Right' not in t and 'Correct is' not in t and '🚩' not in t
    assert page.locator('#rfix').count() == 0


def test_the_admin_makes_an_issue_of_a_passed_on_recording_with_a_comment(page):
    """Issue #166: next to ✗ Remove and Later › a calm 🐙 Make an issue with the optional comment field of notes; it
    answers every suggestion `issue`, and the item leaves the list. Still no ✓, ✎ or 🚩."""
    page.evaluate(SPY); page.evaluate(SUP, ['en', 'admin'])
    page.evaluate("""()=>{REVQ=[{q:'audio:ani_cow|luo',kind:'audio',lang:'admin',id:'ani_cow',now:false,
      opts:[{c:'ddddddddddd1',by:'Helper 1',at:5,fwd:'the Dholuo super-helper',url:'review/audio/x.webm'},
            {c:'ddddddddddd2',by:'Helper 2',at:6,fwd:'the Dholuo super-helper',url:'review/audio/y.webm'}]}];go('rev',{})}"""); page.wait_for_timeout(300)
    t = page.inner_text('#app')
    assert 'Passed on as not OK.' in t and '✗ Remove' in t and 'Later ›' in t and '✓' not in t and '✎' not in t and '🚩' not in t
    b = page.locator('#app button.btn.alt:has-text("🐙 Make an issue")'); assert b.count() == 1
    assert page.locator('#riss').count() == 0 and page.evaluate("()=>FA.length") == 0
    b.click(); page.wait_for_timeout(100)
    assert page.locator('#riss').count() == 1 and page.locator('#app button:has-text("🐙 Make an issue")').count() == 0
    assert '✗ Remove' in page.inner_text('#app') and page.evaluate("()=>Object.keys(S.rev.ans).length") == 0
    page.fill('#riss', '  The clip is empty: the app saved nothing?  ')
    page.click('#rissgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>['ddddddddddd1','ddddddddddd2'].map(c=>[S.rev.ans[c].a,S.rev.ans[c].v])") == [['issue', 'The clip is empty: the app saved nothing?']] * 2
    assert 'All checked' in page.inner_text('#app') and page.evaluate("()=>$('toast').textContent").startswith('🐙 Becomes an issue')
    assert page.evaluate("()=>[ctx.iss, unsentAnswers().length]") == [False, 2]
    page.click('text=↶ undo'); page.wait_for_timeout(100)                                             # undo brings it back
    assert page.evaluate("()=>[openItems().length, S.rev.ans.ddddddddddd1]") == [1, None] and page.locator('#riss').count() == 0


def test_the_admin_makes_an_issue_of_a_passed_on_edit_without_a_comment(page):
    page.evaluate(SUP, ['en', 'admin'])
    page.evaluate("""()=>{REVQ=[{q:'edit:ani_dog',kind:'edit',lang:'admin',id:'ani_dog',now:'',opts:[{c:'bbbbbbbbbbb1',by:'Helper 1',at:5,fwd:'the Dholuo super-helper',luo:'rude word'},
      {c:'bbbbbbbbbbb2',by:'Helper 2',at:6,fwd:'the Dholuo super-helper',luo:'guok?'}]},
      {q:'word:mango juice',kind:'word',lang:'admin',id:'',opts:[{c:'ccccccccccc1',by:'Helper 1',at:5,fwd:'the Dholuo super-helper',en:'mango juice',luo:'a joke',pic:'🥭'}]}];
      go('rev',{})}"""); page.wait_for_timeout(200)
    t = page.inner_text('#app'); assert 'rude word' in t and '✗ Remove' in t and 'Right' not in t and 'Correct is' not in t and '✓' not in t
    page.click('#app button.btn.alt:has-text("🐙 Make an issue")'); page.wait_for_timeout(100)
    page.click('text=Later ›'); page.wait_for_timeout(100)                                           # Later closes the comment field
    assert 'a joke' in page.inner_text('#app') and page.locator('#riss').count() == 0
    page.click('#app button.btn.alt:has-text("🐙 Make an issue")'); page.wait_for_timeout(100)
    page.click('#rissgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>[S.rev.ans.ccccccccccc1.a, S.rev.ans.ccccccccccc1.v, S.rev.ans.bbbbbbbbbbb1]") == ['issue', '', None]
    page.evaluate("()=>{ctx.skip=[];render()}"); page.wait_for_timeout(100)                         # the edit again: both suggestions
    page.click('#app button.btn.alt:has-text("🐙 Make an issue")'); page.wait_for_timeout(100); page.click('#rissgo'); page.wait_for_timeout(100)
    assert page.evaluate("()=>['bbbbbbbbbbb1','bbbbbbbbbbb2'].map(c=>S.rev.ans[c].a)") == ['issue', 'issue'] and 'All checked' in page.inner_text('#app')
    page.evaluate("()=>go('outbox')"); page.wait_for_timeout(400)
    assert page.inner_text('#app').count('make a GitHub issue') == 3
