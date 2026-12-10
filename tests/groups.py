"""Which test file runs in which parallel job on GitHub (#270). Not a test file itself (pytest collects test_*.py).

   python tests/groups.py                 lists the parts and their files
   python tests/groups.py 2               runs part 2 (python -m pytest -q <its files>), as a CI job does
   python tests/groups.py 2 -- -x         … with more pytest options after --
   python tests/groups.py ffmpeg 2        prints yes if part 2 runs a test file that needs ffmpeg, else no

The workflows run every part as its own job (.github/workflows/suite.yml, matrix `part`) and a last job `test`
that is green only when every part is green. `python -m pytest -q tests` on one machine still runs everything.

Rules:
- A file named in no part runs in the LAST part, so a new test file is never left out (tests/test_groups.py
  checks that every tests/test_*.py runs in exactly one part, and that the matrix in suite.yml has every part).
- Inside a part the files run in the same order as in the whole run (sorted by name).
- Every part runs with NP_NO_POLISH=1 from the start. In the whole run test_apostrophe_server.py, the second file
  collected, sets it for the rest of the run; tools/merge_contributions.py reads it once, when it is imported. A
  part without it would import that module with ffmpeg switched on (test_recorder_main.py imports it through
  test_recording_week.py), and test_review.py then fails (its fake recordings get flagged). Seen before #270.
- ffmpeg (#289): a part installs it on GitHub only if it runs a file named in FFMPEG (`python tests/groups.py ffmpeg 4`
  says yes or no, .github/workflows/suite.yml asks before its install step). Every part runs with NP_NO_POLISH=1, so
  only tests that call ffmpeg themselves use it; without it they are skipped, which is right on a machine at home
  and wrong on GitHub: there such a part does not start without ffmpeg. tests/test_groups.py checks that every test
  file that looks for ffmpeg is named in FFMPEG.
- Balance the parts by time (`pytest --durations=0`, summed per file; numbers in #270). When the last part
  grows longer than the others, move files from it into a named part.
"""
import os, pathlib, shutil, subprocess, sys

TESTS = pathlib.Path(__file__).resolve().parent

# Balanced by the seconds per file of a whole run on 9 Dec 2026 (this session, 1,673 s in all with the three files
# added that day; GitHub is a little faster): 403 to 432 s per part.
PARTS = [
    # 1: tracing board and letter introduction, the long layout file, the answer's sound of #248 (403 s + about 110 s:
    #    moved here on 10 Dec 2026 so the last part does not grow; rebalance with the next numbers)
    ['test_answer_layout.py', 'test_answer_sound.py', 'test_letter_intro_low.py', 'test_writing_check.py', 'test_writing_fade.py'],
    # 2: tracing board, the course rules (432 s)
    ['test_course.py', 'test_writing.py', 'test_writing_eight.py', 'test_writing_mm.py', 'test_writing_startdot.py',
     'test_writing_touch.py'],
    # 3: the next longest files: letter row, recorder, helpers' files and sends, memory, booklets (418 s)
    ['test_book_pages.py', 'test_contributions.py', 'test_file_backup.py', 'test_header_adults.py',
     'test_instructions.py', 'test_letter_row.py', 'test_low_end_css.py', 'test_memory_end.py', 'test_path_back.py',
     'test_recorded_list.py', 'test_recorder_main.py', 'test_send.py', 'test_tap_sounds.py'],
    # 4: every file not named above (421 s, 50 files)
]

# The test files that call ffmpeg themselves (the recording checks of #78). Only a part that runs one of them installs it.
FFMPEG = ['test_checks.py']

def all_files():
    return sorted(p.name for p in TESTS.glob('test_*.py'))

def parts():
    """The files of every part, in run order; the last part gets every file named nowhere."""
    files = all_files()
    named = [[f for f in files if f in p] for p in PARTS]
    rest = [f for f in files if not any(f in p for p in PARTS)]
    return named + [rest]

def main(argv):
    extra = argv[argv.index('--') + 1:] if '--' in argv else []
    argv = argv[:argv.index('--')] if '--' in argv else argv
    ps = parts()
    needs = lambda n: any(f in FFMPEG for f in ps[n - 1])
    if not argv:
        for i, p in enumerate(ps, 1): print('part %d (%d files%s): %s' % (i, len(p), ', with ffmpeg' if needs(i) else '', ' '.join(p)))
        return 0
    if argv[0] == 'ffmpeg':                             # does this part need ffmpeg? for the workflow's install step
        n = int(argv[1])
        if not 1 <= n <= len(ps): print('::error::no part %d (1 to %d)' % (n, len(ps))); return 2
        print('yes' if needs(n) else 'no'); return 0
    n = int(argv[0])
    if len(argv) > 1 and int(argv[1]) != len(ps):     # the job count of the workflow's matrix
        print('::error::the workflow runs %s parts, tests/groups.py has %d: a part would not run' % (argv[1], len(ps)))
        return 2
    if not 1 <= n <= len(ps): print('::error::no part %d (1 to %d)' % (n, len(ps))); return 2
    if needs(n) and os.environ.get('GITHUB_ACTIONS') and not shutil.which('ffmpeg'):
        print('::error::part %d runs %s, which need ffmpeg, and ffmpeg is not installed: their tests would be skipped without a word'
              % (n, ', '.join(f for f in ps[n - 1] if f in FFMPEG)))
        return 2
    print('part %d of %d: %s' % (n, len(ps), ' '.join(ps[n - 1])), flush=True)
    env = {**os.environ, 'NP_NO_POLISH': '1'}
    cmd = [sys.executable, '-m', 'pytest', '-q'] + ['tests/' + f for f in ps[n - 1]] + extra
    return subprocess.run(cmd, cwd=TESTS.parent, env=env).returncode

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
