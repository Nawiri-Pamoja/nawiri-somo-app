"""#288: a Dholuo word that a child traces at the dots level (letter lessons and review lessons of stage B) has at most
   four characters, counted with luoOf(it).length (the apostrophe of ng' counts): on the small word board five-character
   words fail too often. The word a review lesson gives to copy freely is not judged and keeps five characters; it is never
   the traced word. Where no word fits, the lesson has no word screen. Back to five with the bigger word board (#81)."""

# every letter lesson, built 5 times: its words (clear picture words with the letter, as letterSession() takes them)
# and its writing screens in order
LETTERS = """()=>PATH.filter(u=>u.kind==='LT').map(u=>({id:u.id, l:u.l,
  words:decWords(u.known,true).filter(it=>LG(luoOf(it)).includes(u.l)).map(luoOf),
  runs:[0,1,2,3,4].map(()=>letterSession(u).filter(e=>e.t==='write').map(e=>({text:e.text, lvl:e.lvl, it:e.it?e.it.id:null, luo:e.it?luoOf(e.it):null})))}))"""

# every review lesson, built `reps` times (its words are drawn by lot): the words it may use and its writing screens with a word
REVIEWS = """(reps)=>PATH.filter(u=>u.kind==='LR').map(u=>({id:u.id, words:decWords(u.known,true).map(luoOf),
  runs:Array.from({length:reps},()=>reviewLit(u).filter(e=>e.t==='write'&&e.it).map(e=>({text:e.text, lvl:e.lvl, it:e.it.id, luo:luoOf(e.it)})))}))"""
REPS = 200

def test_traced_word_has_at_most_four_characters(page):
    letters, reviews = page.evaluate(LETTERS), page.evaluate(REVIEWS, REPS)
    assert len(letters) == 27 and len(reviews) == 9
    traced = [(u['id'], e) for u in letters + reviews for q in u['runs'] for e in q if e['lvl'] == 2 and e['it']]
    assert [(i, e['text']) for i, e in traced if len(e['text']) > 4 or e['text'] != e['luo']] == []
    assert any(len(e['text']) == 4 for _, e in traced)                       # the limit is four, not less
    # the lessons keep the screen wherever a word fits: most letter lessons and every review lesson but the first
    assert len({i for i, _ in traced if i.startswith('B_l_')}) >= 15
    assert {i for i, _ in traced if i.startswith('B_rv_')} == {u['id'] for u in reviews[1:]}

def test_letter_lesson_traces_its_shortest_word_or_none(page):
    for u in page.evaluate(LETTERS):
        fit = [w for w in u['words'] if len(w) <= 4]
        for q in u['runs']:
            word = [e for e in q if e['lvl'] == 2 and e['it']]
            if not fit: assert word == [], u['id']
            else:                                                            # one word, the last screen, a shortest one
                assert len(word) == 1 and q[-1] == word[0], u['id']
                assert word[0]['text'] in fit and len(word[0]['text']) == min(len(w) for w in u['words']), u['id']
            # the three letter screens stay: guided, dots, free
            assert [(e['text'], e['lvl']) for e in q[:3]] == [(u['l'], 1), (u['l'], 2), (u['l'], 3)], u['id']

def test_f_j_ng_have_no_word_to_trace_and_keep_their_syllable(page):
    """With the words as they were on 10 Dec 2026 the shortest clear picture word of these four lessons has five
       characters (ofuko, njugu, rangi, wang'): they have no word screen and end with their syllable. The word lists
       are not fixed: a super-helper's new or corrected word of at most four characters with one of these letters goes
       live with a send and rightly gives its lesson a word to trace again. So the test follows the words that are
       there (a lesson that has got a short word is left to the rule test above) and never stops a send or a deploy
       because a word changed (the reviewer's open question 1)."""
    units = {u['l']: u for u in page.evaluate(LETTERS)}
    for l in ('f', 'j', 'ng', "ng'"):
        u = units[l]
        if any(len(w) <= 4 for w in u['words']): continue
        for q in u['runs']:
            # the letter guided, with dots and free, then the syllable with dots: no word screen
            assert [(e['text'], e['lvl'], e['it']) for e in q] == [(l, 1, None), (l, 2, None), (l, 3, None), (l + 'e', 2, None)], (l, q)
    # no word to trace exactly where no word fits: nowhere else has #288 taken the screen away
    none = sorted(u['l'] for u in units.values() if not any(e['it'] for q in u['runs'] for e in q))
    assert none == sorted(u['l'] for u in units.values() if not any(len(w) <= 4 for w in u['words'])), none

def test_word_to_copy_is_another_word_of_at_most_five(page):
    reviews = page.evaluate(REVIEWS, REPS)
    copies, both = [], 0
    for u in reviews:
        for q in u['runs']:
            tr, cp = [e for e in q if e['lvl'] == 2], [e for e in q if e['lvl'] == 'copy']
            assert len(tr) <= 1 and len(cp) <= 1 and len(q) == len(tr) + len(cp), (u['id'], q)
            assert all(e['text'] == e['luo'] and e['text'] in u['words'] for e in q), (u['id'], q)   # only words of letters taught
            if tr: assert len(tr[0]['text']) <= 4, (u['id'], q)
            if cp:
                assert len(cp[0]['text']) <= 5, (u['id'], q)
                copies.append(cp[0]['text'])
            if tr and cp:
                both += 1
                assert tr[0]['it'] != cp[0]['it'] and tr[0]['text'] != cp[0]['text'], (u['id'], q)
                assert q == [tr[0], cp[0]], u['id']                          # the order of the screens: trace, then copy
    assert both > REPS and any(len(t) == 5 for t in copies)                  # the word to copy keeps five characters
