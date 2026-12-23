#!/usr/bin/env python3
"""Builds index.html from src/.  Usage: python3 build.py      (needs: pip install fonttools)
   First merges the helpers' exports in contributions/ (tools/merge_contributions.py), then builds.
   index.html is one self-contained file: app code, content, logo and the school font are all inside it."""
import base64, hashlib, json, os, re, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, 'tools'))
import make_font, merge_contributions, ui_icons

merge_contributions.main(here)

src = lambda n: open(os.path.join(here, 'src', n), encoding='utf-8').read()
tmp = os.path.join(tempfile.mkdtemp(), 'nphand.woff')
make_font.main(os.path.join(here, 'src', 'data_hand.js'), tmp)
font = base64.b64encode(open(tmp, 'rb').read()).decode()
css = ("@font-face{font-family:NPHand;src:url(data:font/woff;base64,%s) format('woff');font-display:block;size-adjust:112%%}\n" % font) + src('app.css')
cfg = json.load(open(os.path.join(here, 'config.json'), encoding='utf-8'))      # where "Send" goes (worker/README.md)
if os.environ.get('SOMO_SEND_URL') is not None: cfg['sendUrl'] = os.environ['SOMO_SEND_URL']
cfg['sendUrl'] = cfg.get('sendUrl', '').rstrip('/')
check = {k: v for k, v in json.load(open(os.path.join(here, 'tools', 'check.json'), encoding='utf-8')).items() if k != 'about'}   # the server's check numbers (#136)
def md_html(md):
    """HELPERS.md → simple HTML, so the guide is inside the app and works offline (headings, lists, bold, code)."""
    import html as H, re
    def inline(t):
        t = H.escape(t, quote=False)
        t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', t)
        t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)\*(?!\w)', r'<i>\1</i>', t)
        return re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    out, para, depth = [], [], 0
    def flush():
        nonlocal para
        if para: out.append('<p>' + inline(' '.join(para)) + '</p>'); para = []
    def lists(n):
        nonlocal depth
        while depth < n: out.append('<ul>'); depth += 1
        while depth > n: out.append('</ul>'); depth -= 1
    for line in md.splitlines():
        m = re.match(r'^(\s*)- (.*)', line)
        if m: flush(); lists(len(m.group(1)) // 2 + 1); out.append('<li>' + inline(m.group(2)) + '</li>'); continue
        if depth and line.startswith('  ') and line.strip(): out[-1] = out[-1][:-5] + ' ' + inline(line.strip()) + '</li>'; continue
        lists(0)
        if not line.strip(): flush(); continue
        h = re.match(r'^(#+) (.*)', line)
        if h: flush(); n = min(len(h.group(1)) + 1, 4); out.append('<h%d>%s</h%d>' % (n, inline(h.group(2)), n)); continue
        para.append(line.strip())
    flush(); lists(0)
    return '\n'.join(out)
def pictures():
    """Pictures as files (issue #59): pics/noto/ (Noto emoji, picture → file in index.json) and pics/own/<item id>.svg
       (the illustrator's pictures). Returns the maps injected as PICS (picture without FE0F → fingerprint; the file name
       is its code points, computed by the app) and OWN (item id → fingerprint), and writes pics/manifest.json (every URL
       with ?v=fingerprint) for the service worker. The files themselves stay outside index.html."""
    d = os.path.join(here, 'pics'); fp = lambda f: hashlib.sha1(open(f, 'rb').read()).hexdigest()[:8]
    code = lambda g: '_'.join('%x' % ord(c) for c in g if c != '\ufe0f')
    pics, own, urls = {}, {}, []
    idx = os.path.join(d, 'noto', 'index.json')
    for g, f in (json.load(open(idx, encoding='utf-8')) if os.path.exists(idx) else {}).items():
        path = os.path.join(d, 'noto', f)
        if f != code(g) + '.svg' or not os.path.isfile(path): print('pics: skipped', g, f); continue
        v = pics[g.replace('\ufe0f', '')] = fp(path); urls.append('pics/noto/%s?v=%s' % (f, v))
    od = os.path.join(d, 'own')
    for f in sorted(os.listdir(od) if os.path.isdir(od) else []):
        if re.fullmatch(r'[\w-]+\.svg', f): v = own[f[:-4]] = fp(os.path.join(od, f)); urls.append('pics/own/%s?v=%s' % (f, v))
    if os.path.isdir(d): json.dump(sorted(urls), open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8'), indent=0)
    return pics, own
PICS, OWN = pictures()
UI = ui_icons.load(os.path.join(here, 'design', 'icons', 'ui'))   # control icons (#58): name → inline SVG; none yet = the emoji stay
guide = md_html(open(os.path.join(here, 'HELPERS.md'), encoding='utf-8').read())
js = 'const CONFIG = %s;\nconst CHECK = %s;\nconst GUIDE = %s;\nconst PICS = %s;\nconst OWN = %s;\nconst UI = %s;\n' % (json.dumps(cfg), json.dumps(check, separators=(',', ':')), json.dumps(guide, ensure_ascii=False).replace('</', '<\\/'), json.dumps(PICS, ensure_ascii=False, separators=(',', ':')), json.dumps(OWN, separators=(',', ':')), json.dumps(UI, separators=(',', ':')).replace('</', '<\\/')) + '\n'.join(src(n) for n in ['logo.js', 'data_hand.js', 'data_words.js', 'data_talk.js', 'data_read.js', 'data_books.js', 'data_ins.js', 'data_community.js', 'app_core.js', 'app_session.js', 'app_write.js', 'app_views.js', 'app_send.js', 'app_nav.js'])
html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#138a40">
<title>Nawiri Pamoja – Dholuo ↔ English</title>
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/icon-192.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<style>
{css}</style>
</head>
<body>
<header id="hdr"><button id="hhome" onclick="go('who')" aria-label="Main menu: choose a learner"><img id="hlogo" class="logo" alt=""><span id="hme"></span></button><h1>Nawiri Pamoja</h1><div id="hstat"></div></header>
<main id="app"></main>
<nav id="nav"></nav>
<div id="toast"></div>
<script>
{js}
</script>
</body>
</html>
'''
out = sys.argv[1] if len(sys.argv) > 1 else here
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(html)
print('built', os.path.join(out, 'index.html'), len(html.encode()), 'bytes')
