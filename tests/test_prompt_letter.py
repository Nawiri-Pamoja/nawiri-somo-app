"""#112: the big handwriting letter in a prompt card (first sound, capitals, find the letter) stays inside the white card:
   ascenders, the apostrophe of ng' and descenders (g, j, ny, p, y) included. Seen at 360 px on a phone."""
import pytest

# the ink of the letter, not its line box: the text's font box minus the empty space the canvas measures above and below the ink
INK = """() => { const s = document.querySelector('#exb .prompt .hand.xl'), k = s.closest('.card').getBoundingClientRect();
  const r = document.createRange(); r.selectNodeContents(s); const b = r.getBoundingClientRect();
  const c = document.createElement('canvas').getContext('2d'); c.font = getComputedStyle(s).fontSize + ' NPHand';
  const m = c.measureText(s.textContent);
  return [s.textContent, b.top + m.fontBoundingBoxAscent - m.actualBoundingBoxAscent - k.top, k.bottom - (b.bottom - m.fontBoundingBoxDescent + m.actualBoundingBoxDescent)]; }"""

EXS = {
    'first': "Object.assign({}, firstSound('m', 1)[0], {l: L})",
    'cap': "{t: 'ch', kind: 'cap', prompt: H(L, 'xl'), opts: [{v: 'a', h: H('a', 'lg')}, {v: 'b', h: H('b', 'lg')}], ans: 'a'}",
    'find': "{t: 'find', l: L, cells: [L, 'a', L, 'm']}",
}

@pytest.mark.parametrize('width', [320, 360])
@pytest.mark.parametrize('kind', list(EXS))
def test_prompt_letter_inside_card(page, kind, width):
    page.set_viewport_size({'width': width, 'height': 740})
    page.evaluate("() => { ctx = {av: '🦁'}; mkP('en', 'A'); }")
    page.evaluate("() => document.fonts.ready")
    letters = [chr(c) for c in range(65, 91)] if kind == 'cap' else page.evaluate("() => LIT_SEQ")
    out = []
    for L in letters:
        page.evaluate("(L) => startSession(PATH[0], [" + EXS[kind] + "])", L)
        t, top, bottom = page.evaluate(INK)
        assert t == L
        if top < 2 or bottom < 2: out.append((L, round(top, 1), round(bottom, 1)))   # px between the ink and the card's edge
    assert out == [], out
