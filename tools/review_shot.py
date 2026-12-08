#!/usr/bin/env python3
"""Photos and measurements of one screen at fixed window sizes, for checking a change before a pull request is merged.

Used by the pull-request reviewer (job `review` in .github/workflows/claude.yml) and by whoever checks a change by hand.
Not part of the app and no new library: it uses the tests' browser (Playwright).

    python3 build.py
    python3 tools/review_shot.py --name row --js "ctx={av:'🦁',name:'Ann'};mkP('en','A');go('home',{stage:'B'})"

--js runs in the page once it has loaded, the way the tests use page.evaluate (the tests of a screen show how to get
there); it may use `await`; --js-file reads it from a file. --then runs after --wait, e.g. a tap. Each size gets a new, empty browser profile.
For each size: one photo of what the window shows on arrival (`<out>/<name>-<W>x<H>.png`, with --full also the whole
page), and one line of measurements, also written to `<out>/<name>.json`:

    window    width and height of the window in CSS px (1 mm on a phone is about 6.3 CSS px)
    page      width and height of the whole page; scrollY = how far the screen scrolled by itself
    wider     the page is wider than the window
    below     things to tap that are not completely inside the window on arrival (cut off, below the edge or above it);
              each entry: what it is, and its box [left, top, width, height] in CSS px (at most 30 per list)
    small     things to tap narrower or lower than 44 px
    squeezed  text of 4 or more characters in a box narrower than 40 px, or cut off by its box
    outside   anything visible that reaches beyond the left or right edge (not inside a strip that scrolls sideways)
    errors    JavaScript errors of the page

The numbers only point at things to look at: open every photo and look at it.
"""
import argparse, json, os, pathlib, shutil, sys

SIZES = '360x560,360x616,320x568'      # the small windows the builders' tests tend to miss (360x740 and 412x860 are in the tests)

# W, H: the size asked for. On a phone a page that is wider than the window is shown smaller (innerWidth grows), so the
# window's own numbers would hide exactly the mistake that is looked for.
MEASURE = r"""([W, H]) => {
  const doc = document.documentElement;
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (!(r.width > 0 && r.height > 0) || s.visibility === 'hidden' || s.display === 'none') return false;
    for (let x = e; x && x !== doc; x = x.parentElement) if (+getComputedStyle(x).opacity < 0.02) return false;
    return true; };
  const what = e => ((e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 32)) || ('<' + e.tagName.toLowerCase() + (e.className && e.className.baseVal === undefined ? '.' + String(e.className).trim().replace(/\s+/g, '.') : '') + '>');
  const box = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
  const row = e => ({what: what(e), box: box(e)});
  const list = a => a.length > 30 ? [...a.slice(0, 30).map(row), {what: '… and ' + (a.length - 30) + ' more', box: []}] : a.map(row);
  const taps = [...document.querySelectorAll('button, a[href], input, select, textarea, [onclick], [role=button]')].filter(e => !e.disabled && vis(e));
  const ownText = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
  const all = [...document.body.querySelectorAll('*')].filter(vis);
  const squeezed = all.filter(e => { const t = ownText(e); if (t.length < 4) return false;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width < 40 || (s.overflow !== 'visible' && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1)); });
  // not what sits in a strip that scrolls sideways or is cut by its box (the stage tiles): that is meant to reach beyond
  const clipped = e => { for (let x = e.parentElement; x && x !== document.body; x = x.parentElement) if (getComputedStyle(x).overflowX !== 'visible') return true; return false; };
  const outside = all.filter(e => { const r = e.getBoundingClientRect(); return (r.right > W + 1 || r.left < -1) && !clipped(e); })
    .filter((e, i, a) => !a.some(x => x !== e && e.contains(x)));          // only the innermost ones
  return {window: [W, H], page: [doc.scrollWidth, doc.scrollHeight], scrollY: Math.round(scrollY), wider: doc.scrollWidth > W + 1,
    below: list(taps.filter(e => { const r = e.getBoundingClientRect(); return r.bottom > H + 0.5 || r.top < -0.5; })),
    small: list(taps.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; })),
    squeezed: list(squeezed), outside: list(outside)};
}"""


def launch(p):
    kw = {'args': ['--no-sandbox', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']}
    if os.environ.get('CHROME'): kw['executable_path'] = os.environ['CHROME']
    try: return p.chromium.launch(**kw)
    except Exception:                            # Playwright's own browser not downloaded: use an installed Chrome
        ch = 'executable_path' not in kw and (shutil.which('google-chrome') or shutil.which('chromium'))
        if not ch: raise
        return p.chromium.launch(executable_path=ch, **kw)


def main():
    ap = argparse.ArgumentParser(description='Photos and measurements of one screen at fixed window sizes.')
    ap.add_argument('--name', required=True, help='name of the screen, used for the file names (letters, digits, - and _)')
    ap.add_argument('--js', default='', help='JavaScript that brings the app to the screen (runs in the page, may use await)')
    ap.add_argument('--js-file', default='', help='a file with that JavaScript instead of --js (no trouble with quotes)')
    ap.add_argument('--then', default='', help='JavaScript to run after --wait, e.g. a tap; the photo comes after another --wait')
    ap.add_argument('--sizes', default=SIZES, help='window sizes, default ' + SIZES)
    ap.add_argument('--wait', type=int, default=600, help='milliseconds to wait before the photo (default 600)')
    ap.add_argument('--full', action='store_true', help='also a photo of the whole page')
    ap.add_argument('--out', default='.review/shots', help='folder for the photos (default .review/shots)')
    ap.add_argument('--app', default='index.html', help='the built app (default ./index.html: run python3 build.py first)')
    a = ap.parse_args()
    if not all(c.isalnum() or c in '-_' for c in a.name): sys.exit('--name: only letters, digits, - and _')
    app = pathlib.Path(a.app).resolve()
    if not app.exists(): sys.exit(f'{app} not found: run python3 build.py first')
    try: sizes = [tuple(int(n) for n in s.lower().split('x')) for s in a.sizes.split(',') if s.strip()]
    except ValueError: sys.exit('--sizes: like 360x560,320x568')
    if a.js_file: a.js = pathlib.Path(a.js_file).read_text(encoding='utf-8')
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    res, bad = [], False
    with sync_playwright() as p:
        b = launch(p)
        for w, h in sizes:
            c = b.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, device_scale_factor=2)
            # headless Chrome has no voices; the tests pretend to have an English one, so the same screens appear here
            c.add_init_script("try{speechSynthesis.getVoices=()=>[{name:'Test English',lang:'en-GB'}]}catch(e){}")
            pg = c.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(app.as_uri()); pg.wait_for_timeout(500)
            for code in (a.js, a.then):
                if not code: continue
                try: pg.evaluate('async () => {' + code + '\n}')
                except Exception as e: errs.append('the JavaScript given failed: ' + str(e).splitlines()[0])
                pg.wait_for_timeout(a.wait)
            f = out / f'{a.name}-{w}x{h}.png'
            pg.screenshot(path=str(f))
            if a.full: pg.screenshot(path=str(out / f'{a.name}-{w}x{h}-full.png'), full_page=True)
            m = pg.evaluate(MEASURE, [w, h]); m['errors'] = errs; m['photo'] = str(f)
            res.append(m); bad = bad or bool(errs)
            print(json.dumps(m, ensure_ascii=False))
            c.close()
        b.close()
    (out / f'{a.name}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
