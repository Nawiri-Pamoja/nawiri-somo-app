"""The photo tool of the review (tools/review_shot.py, used by the job `review` in .github/workflows/claude.yml and by
hand): for each window size one photo of what the window shows, and measurements that point at what a person would see –
a button below the window, a small one, squeezed text, something beyond the right edge. All inputs are fixed."""
import json, os, struct, subprocess, sys
from conftest import ROOT

# a profile, then four things the measurements must name (fixed positions; the page itself stays as it is)
JS = """ctx = {av: '🦁', name: 'Ann'}; mkP('en', 'A'); go('home');
  const add = (tag, text, css) => { const e = document.createElement(tag); e.textContent = text; e.style.cssText = 'position:absolute;' + css; document.body.appendChild(e); };
  add('button', 'LowButton', 'left:10px;top:' + (innerHeight - 20) + 'px;width:120px;height:60px');
  add('button', 'Tiny', 'left:10px;top:60px;width:20px;height:20px;padding:0');
  add('div', 'squeezed text', 'left:200px;top:60px;width:29px;overflow:hidden;height:20px');
  add('div', 'wide', 'left:' + (innerWidth - 10) + 'px;top:120px;width:60px;height:20px');"""


def run(tmp, *args):
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'review_shot.py'), '--out', str(tmp), '--app', str(ROOT / 'index.html'), *args],
                       capture_output=True, text=True, env={**os.environ}, timeout=120)
    return r, [json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]


def png_size(f):
    with open(f, 'rb') as fh: head = fh.read(24)
    assert head[:8] == b'\x89PNG\r\n\x1a\n'
    return struct.unpack('>II', head[16:24])


def test_photos_and_measurements_at_each_size(app_url, tmp_path):
    r, res = run(tmp_path, '--name', 'path', '--js', JS, '--sizes', '360x560,320x568', '--wait', '300', '--full')
    assert r.returncode == 0, r.stdout + r.stderr
    assert [m['window'] for m in res] == [[360, 560], [320, 568]]
    for m, (w, h) in zip(res, [(360, 560), (320, 568)]):
        f = tmp_path / f'path-{w}x{h}.png'
        assert m['photo'] == str(f) and png_size(f) == (2 * w, 2 * h)          # the window, at twice the pixels: small text stays readable
        assert png_size(tmp_path / f'path-{w}x{h}-full.png')[1] >= 2 * h
        names = lambda k: [x['what'] for x in m[k]]
        assert 'LowButton' in names('below') and 'Tiny' not in names('below')
        assert 'Tiny' in names('small') and 'LowButton' not in names('small')
        assert names('squeezed').count('squeezed text') == 1
        assert 'wide' in names('outside') and m['wider']
        assert next(x for x in m['small'] if x['what'] == 'Tiny')['box'] == [10, 60, 20, 20]
        assert m['errors'] == []
    assert json.loads((tmp_path / 'path.json').read_text(encoding='utf-8')) == res


def test_a_page_error_is_reported(app_url, tmp_path):
    r, res = run(tmp_path, '--name', 'broken', '--js', "setTimeout(() => { nothingHere() }, 0)", '--sizes', '360x560', '--wait', '300')
    assert r.returncode == 1 and len(res) == 1 and 'nothingHere' in res[0]['errors'][0]
    r, res = run(tmp_path, '--name', 'broken2', '--js', "this is not JavaScript", '--sizes', '360x560', '--wait', '100')
    assert r.returncode == 1 and 'the JavaScript given failed' in res[0]['errors'][0]
    assert subprocess.run([sys.executable, str(ROOT / 'tools' / 'review_shot.py'), '--name', 'no/such', '--out', str(tmp_path)], capture_output=True).returncode != 0


def test_javascript_from_a_file(app_url, tmp_path):
    (tmp_path / 'go.js').write_text("ctx = {av: '🦁', name: \"Ann's\"}; mkP('en', 'A'); go('home');", encoding='utf-8')
    r, res = run(tmp_path, '--name', 'file', '--js-file', str(tmp_path / 'go.js'), '--sizes', '320x568', '--wait', '200')
    assert r.returncode == 0 and res[0]['errors'] == [] and not res[0]['wider'] and res[0]['outside'] == []     # the stage strip scrolls sideways: not "outside"
