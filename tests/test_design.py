import subprocess, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_design_tokens_css_is_generated_from_tokens_json():
    """design/tokens.css must be made from design/tokens.json (tools/design_tokens.py), never copied from the design system."""
    r = subprocess.run([sys.executable, 'tools/design_tokens.py', '--check'], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_design_tokens_use_the_logo_colours():
    import json
    t = {x['name']: x['value'].lower() for x in json.load(open(os.path.join(ROOT, 'design', 'tokens.json')))['color']['tokens']}
    assert (t['brand-blue'], t['brand-orange'], t['brand-leaf'], t['brand-green']) == ('#1c75b8', '#f89c36', '#2bb454', '#129e49')
