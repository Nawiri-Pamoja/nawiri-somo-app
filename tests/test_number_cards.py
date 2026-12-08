"""#228: a number shown as a picture (200, 500, 1000) stays inside its choice card.
   Seen on 8 Dec in the deploy: `test_a_tap_moves_nothing[pick hear-wrong]` drew '200' as its random second card. At 84 px
   the digits were wider than half a 360 px window, the column grew, the card stuck out to the right ('1000': 41 px
   beyond the window) and the page moved sideways with the tap. The items are computed from the data, not hand-picked."""
import pytest

TXT = r"""() => Object.values(ITEMS).filter(i => i.kind === 'w' && i.picOk && [...i.pic].length > 2 && /^[\w½=']+$/.test(i.pic)).map(i => i.id)"""
START = """(n) => { ctx = {av: '🦁'}; mkP('en', 'A'); startSession(PATH[0], [pk(I('ani_dog'), 'a>p', null, n)]); }"""
# puts the dog on the first card and item `id` on the last one (the right column: there a wide card left the window), then
# measures: the cards, the text on that card, how far the page can move sideways
PUT = """([id]) => { const st = cur().st, d = st.opts.findIndex(o => o.id === 'ani_dog'), k = st.opts.length - 1;
  [st.opts[0], st.opts[d]] = [st.opts[d], st.opts[0]]; st.opts[k] = I(id); render();
  const os = [...document.querySelectorAll('#exb .opt')], box = e => { const r = e.getBoundingClientRect(); return [r.left, r.right]; };
  const cs = getComputedStyle(os[k]), r = document.createRange(); r.selectNodeContents(os[k].querySelector('.pic'));
  const c = box(os[k]), pad = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth);
  return {k, cards: os.map(box), inner: [c[0] + pad, c[1] - pad], text: box(r), page: document.documentElement.scrollWidth - document.documentElement.clientWidth}; }"""
BOXES = """() => [...document.querySelectorAll('#exb .opt')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })"""

@pytest.mark.parametrize('size', [(360, 740), (320, 568), (412, 860)], ids=lambda s: '%dx%d' % s)
@pytest.mark.parametrize('n', [2, 4])
def test_a_number_stays_inside_its_card(page, size, n):
    page.set_viewport_size({'width': size[0], 'height': size[1]})
    ids = page.evaluate(TXT)
    assert len(ids) >= 3, ids                                                      # 200, 500 and 1000 are among them
    page.evaluate(START, n); page.wait_for_timeout(200)
    for i in ids:
        m = page.evaluate(PUT, [i])
        widths = {round(b - a) for a, b in m['cards']}
        assert len(widths) == 1, (i, m)                                            # every card as wide as the others
        assert m['page'] <= 0, (i, m)                                              # the page cannot move sideways
        assert m['inner'][0] - .5 <= m['text'][0] and m['text'][1] <= m['inner'][1] + .5, (i, m)   # the digits end before the card's padding

def test_a_tap_on_the_widest_number_moves_nothing(page):
    """The case from the deploy, without the luck: the longest number is the wrong card, and it is tapped."""
    page.set_viewport_size({'width': 360, 'height': 740})
    ids = page.evaluate(TXT)
    widest = max(ids, key=lambda i: len(page.evaluate("(i) => I(i).pic", i)))
    page.evaluate(START, 2); page.wait_for_timeout(200)
    k = page.evaluate(PUT, [widest])['k']
    before = page.evaluate(BOXES)
    page.locator('#exb .opt').nth(k).click(); page.wait_for_timeout(200)
    assert page.locator('#exb .opt.bad').count() == 1 and page.locator('#exb button.go').is_visible()
    assert page.evaluate("() => scrollX") == 0 and page.evaluate(BOXES) == before
