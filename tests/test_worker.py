"""The receiving Worker on its own (worker/test_worker.mjs, GitHub simulated): roles, limits, CORS, errors."""
import subprocess
from conftest import ROOT

def test_worker():
    r = subprocess.run(['node', 'test_worker.mjs'], cwd=ROOT / 'worker', capture_output=True, text=True)
    assert r.returncode == 0 and 'passed' in r.stdout, r.stdout + r.stderr
