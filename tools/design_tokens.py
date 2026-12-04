#!/usr/bin/env python3
"""Generate design/tokens.css from design/tokens.json.

design/tokens.json is the copy of the design system's colour list (the source). The CSS is made here, in the repo,
because the design system's own derived files (its tokens.css and api/tokens.md) do not always update.

  python3 tools/design_tokens.py          write design/tokens.css
  python3 tools/design_tokens.py --check  exit 1 if design/tokens.css is not up to date (used by the tests)
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, 'design', 'tokens.json'), os.path.join(ROOT, 'design', 'tokens.css')


def esc(s):
    return s.replace('*/', '* /')


def css(d):
    out = ['/* Nawiri Pamoja — generated from tokens.json by tools/design_tokens.py. Do not edit by hand.',
           '   No @font-face here: the app embeds its own fonts (offline, one file). */', ':root {']
    for grp in ('color', 'shadow', 'spacing', 'radius'):
        for t in d[grp]['tokens']:
            note = f" /* {esc(t['usage'])} */" if t.get('usage') else ''
            out.append(f"  --{t['name']}: {t['value']};{note}")
    fam = d['type']['families']
    for k in ('display', 'sans', 'hand'):
        if k in fam:
            out.append(f'  --font-{k}: {fam[k]};')
    styles = [(g['family'], s) for g in d['type']['groups'] for s in g['styles']]
    for f, s in styles:
        note = f" /* {esc(s['usage'])} */" if s.get('usage') else ''
        out.append(f"  --text-{s['name']}: {s['fontWeight']} {s['fontSize']}/{s['lineHeight']} var(--font-{f});{note}")
    out.append('}')
    for f, s in styles:
        out += [f".{s['name']} {{", f'  font-family: var(--font-{f});', f"  font-size: {s['fontSize']};",
                f"  line-height: {s['lineHeight']};", f"  font-weight: {s['fontWeight']};",
                f"  letter-spacing: {s.get('letterSpacing', 0)};", '}']
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    text = css(json.load(open(SRC, encoding='utf-8')))
    if '--check' in sys.argv:
        ok = os.path.exists(OUT) and open(OUT, encoding='utf-8').read() == text
        print('design/tokens.css is up to date' if ok else 'design/tokens.css is out of date: run python3 tools/design_tokens.py')
        sys.exit(0 if ok else 1)
    open(OUT, 'w', encoding='utf-8').write(text)
    print('wrote design/tokens.css')
