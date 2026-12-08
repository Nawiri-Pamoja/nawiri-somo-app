#!/usr/bin/env python3
"""Control icons (issue #58, step 4): design/icons/ui/<name>.svg → the map UI (name → SVG markup) that build.py injects.

The app's icon('name', '⚙️') shows the SVG inline when UI has it, otherwise the emoji it is given (an emoji without an
icon stays). The SVGs come from the design system by pull request (design/icons/README.md); nothing here draws one.
Only plain drawing is let through: a file with a script, an event handler, a link, a <style>, text or a foreign object
is skipped with a line on the console (design/icons/README.md: no <style>, no text, no fonts).

Usage: python3 tools/ui_icons.py [folder]   – lists the icons that would be embedded and the files skipped."""
import os, re, sys

NAME = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*\.svg')
BAD = re.compile(r'<\s*(script|style|text|foreignObject|image|a|use|iframe)\b|\bon\w+\s*=|\b(xlink:)?href\s*=|javascript:|url\s*\(', re.I)


def clean(svg):
    """One SVG file → its markup on one line, or None if it is not a plain drawing."""
    s = re.sub(r'<\?xml.*?\?>|<!DOCTYPE[^>]*>|<!--.*?-->', '', svg, flags=re.S).strip()
    if not re.match(r'<svg\b[^>]*\bviewBox\s*=', s) or not s.endswith('</svg>') or BAD.search(s): return None
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'>\s+<', '><', s)
    s = re.sub(r'\s(width|height)="[^"]*"', '', s[:s.index('>')]) + s[s.index('>'):]   # the size comes from CSS (.ico)
    return s.replace('<svg ', '<svg aria-hidden="true" focusable="false" ', 1)


def load(folder):
    """{name: markup} for every valid design/icons/ui/<name>.svg, in name order."""
    out = {}
    for f in sorted(os.listdir(folder) if os.path.isdir(folder) else []):
        if not f.endswith('.svg'): continue
        s = clean(open(os.path.join(folder, f), encoding='utf-8').read()) if NAME.fullmatch(f) else None
        if s is None: print('icons: skipped', f); continue
        out[f[:-4]] = s
    return out


if __name__ == '__main__':
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ui = load(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, 'design', 'icons', 'ui'))
    print('%d control icons: %s' % (len(ui), ', '.join(ui) or '–'))
