"""#270: the suite runs in parallel parts on GitHub (tests/groups.py, .github/workflows/suite.yml). No test file may
   be left out, none may run twice, and every workflow that ran the whole suite still runs all of it. No browser."""
import os, pathlib, re, subprocess, sys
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

# #289: ffmpeg only in the part whose tests call it

def test_every_test_file_that_looks_for_ffmpeg_is_named():
    uses = sorted(p.name for p in (ROOT / 'tests').glob('test_*.py')
                  if re.search(r"which\(\s*['\"]ffmpeg|\[\s*['\"]ffmpeg['\"]", p.read_text(encoding='utf-8')))
    assert uses == sorted(groups.FFMPEG), 'tests/groups.py FFMPEG must name every test file that calls ffmpeg'

def test_the_workflow_asks_which_part_needs_ffmpeg():
    ps = groups.parts()
    for i, p in enumerate(ps, 1):
        r = subprocess.run([sys.executable, 'tests/groups.py', 'ffmpeg', str(i)], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0 and r.stdout.strip() == ('yes' if set(p) & set(groups.FFMPEG) else 'no'), i
    assert sum(1 for p in ps if set(p) & set(groups.FFMPEG)) == 1          # one part downloads it, not every part
    s = (WF / 'suite.yml').read_text()
    assert 'python tests/groups.py ffmpeg ${{ matrix.part }}' in s and "steps.ff.outputs.need != 'yes' && '--no-ffmpeg'" in s
    assert "if: steps.ff.outputs.need == 'yes'\n        uses: ./.github/actions/ffmpeg-cache" in s
    for name in ('deploy.yml', 'inbox.yml'):                               # their builds polish recordings: with ffmpeg, from the kept packages
        w = (WF / name).read_text()
        assert w.index('uses: ./.github/actions/ffmpeg-cache') < w.index('bash tools/ci_install.sh fonttools'), name
        assert '--no-ffmpeg' not in w, name

def test_a_part_that_needs_ffmpeg_does_not_start_without_it_on_github():
    n = next(i for i, p in enumerate(groups.parts(), 1) if set(p) & set(groups.FFMPEG))
    env = {**os.environ, 'PATH': '/nonexistent', 'GITHUB_ACTIONS': 'true'}
    r = subprocess.run([sys.executable, 'tests/groups.py', str(n)], cwd=ROOT, capture_output=True, text=True, env=env)
    assert r.returncode == 2 and 'ffmpeg is not installed' in r.stdout and 'test_checks.py' in r.stdout
    assert 'passed' not in r.stdout and 'part %d of' % n not in r.stdout     # it stops before pytest
