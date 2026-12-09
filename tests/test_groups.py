"""#270: the suite runs in parallel parts on GitHub (tests/groups.py, .github/workflows/suite.yml). No test file may
   be left out, none may run twice, and every workflow that ran the whole suite still runs all of it. No browser."""
import pathlib, re, subprocess, sys
import groups

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / '.github' / 'workflows'

def test_every_test_file_runs_in_exactly_one_part():
    files = sorted(p.name for p in (ROOT / 'tests').glob('test_*.py'))
    ps = groups.parts()
    flat = [f for p in ps for f in p]
    assert sorted(flat) == files                          # every file, none twice
    assert all(p for p in ps), 'a part without files'
    named = [f for p in groups.PARTS for f in p]
    assert len(named) == len(set(named)), 'a file named in two parts'
    assert not set(named) - set(files), 'a named file does not exist: %s' % sorted(set(named) - set(files))
    assert all(p == sorted(p) for p in ps)                # the same order as in the whole run
    assert 'test_groups.py' in ps[-1]                     # a file named nowhere (this one) runs in the last part

def test_the_matrix_runs_every_part():
    m = re.search(r'^\s+part: \[([\d, ]+)\]', (WF / 'suite.yml').read_text(), re.M)
    assert m, 'no matrix line "part: [...]" in suite.yml'
    assert [int(x) for x in m.group(1).split(',')] == list(range(1, len(groups.parts()) + 1))

def test_a_wrong_job_count_fails_the_part():
    n = len(groups.parts())
    r = subprocess.run([sys.executable, 'tests/groups.py', '1', str(n + 1)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 2 and 'would not run' in r.stdout
    assert 'passed' not in r.stdout                       # it stops before pytest

def test_every_workflow_that_tested_everything_still_does():
    for name in ('tests.yml', 'deploy.yml', 'inbox.yml'):
        wf = (WF / name).read_text()
        assert 'uses: ./.github/workflows/suite.yml' in wf, name
        assert 'pytest -q tests' not in wf, name          # the whole suite in one job: only the parts
    # the check keeps its name and is green only when every part is
    t = (WF / 'tests.yml').read_text()
    job = t[t.index('\n  test:'):]
    assert 'needs: parts' in job and 'always()' in job and 'needs.parts.result }}" = success' in job
    # publishing and merging a send wait for every part
    assert re.search(r'needs: \[build, parts\]', (WF / 'deploy.yml').read_text())
    i = (WF / 'inbox.yml').read_text()
    assert "needs: [check, parts]" in i and "needs.parts.result == 'success'" in i
