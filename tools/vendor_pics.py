#!/usr/bin/env python3
"""Copies the Noto emoji pictures Somo needs into pics/noto/ (issue #59), so every device shows the same picture,
   also old Android and the darkest skin tone. Run by a person (the @claude app cannot download), not by build.py.

   python3 tools/vendor_pics.py <path to a checkout of github.com/googlefonts/noto-emoji>

   - builds the app, opens it in Chromium (Playwright, as the tests do) and collects every picture the app can show
     as a learning picture: the picture of every item (words, phrases, sentences, booklets, stories, dialogues; with
     tone() already applied) and the profile animals (AVS);
   - copies <noto>/2D/svg/emoji_u<code points>.svg (FE0F dropped) to pics/noto/<code points>.svg;
   - writes pics/noto/index.json (picture → file) and lists what Noto does not have (those stay emoji text).
   Licence of the pictures: Apache 2.0 (2D/svg/LICENSE in the Noto repository), see LICENSE-CONTENT.md."""
import json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'pics', 'noto')

COLLECT = """() => {
  const seg = new Intl.Segmenter(undefined, {granularity: 'grapheme'}), out = new Set(), pict = /\\p{Extended_Pictographic}/u;
  const add = s => { for (const g of seg.segment(String(s || '').replace(/^~/, ''))) if (pict.test(g.segment)) out.add(g.segment); };
  Object.values(ITEMS).forEach(it => add(it.pic));
  AVS.forEach(add);
  return [...out];
}"""

def code(g):
    return '_'.join('%x' % ord(c) for c in g if ord(c) != 0xFE0F)

def collect():
    from playwright.sync_api import sync_playwright
    subprocess.run([sys.executable, os.path.join(ROOT, 'build.py')], check=True, cwd=ROOT, capture_output=True)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto('file://' + os.path.join(ROOT, 'index.html')); pg.wait_for_timeout(500)
        pics = pg.evaluate(COLLECT); b.close()
    return sorted(pics)

def main(argv):
    if len(argv) != 1: print(__doc__); return 1
    src = os.path.join(argv[0], '2D', 'svg')
    if not os.path.isdir(src): print('not a noto-emoji checkout (no 2D/svg):', argv[0]); return 1
    os.makedirs(OUT, exist_ok=True)
    index, missing = {}, []
    for g in collect():
        c = code(g); f = os.path.join(src, 'emoji_u%s.svg' % c)
        if os.path.exists(f):
            shutil.copyfile(f, os.path.join(OUT, c + '.svg')); index[g] = c + '.svg'
        else: missing.append(g)
    for old in os.listdir(OUT):           # files no longer needed
        if old.endswith('.svg') and old not in index.values(): os.remove(os.path.join(OUT, old))
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    size = sum(os.path.getsize(os.path.join(OUT, f)) for f in index.values())
    print('%d pictures, %.1f MB in pics/noto/' % (len(index), size / 1e6))
    if missing: print('not in Noto (stay emoji text):', ' '.join(missing))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
