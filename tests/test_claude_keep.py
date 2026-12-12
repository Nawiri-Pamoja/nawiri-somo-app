"""#298: the last two steps of the job `claude` in .github/workflows/claude.yml, "Keep unpushed work on the branch" and
   "Bring the bot's answer into the issue when the bot could not". The action's own access ends one hour after its
   start: a run that finishes later cannot push or update its comment (10 Dec 2026, #276), although its step ends with
   success. Its finished commit is then pushed with the job's token and still goes to the review, and its answer is
   written into the issue as a new comment.
   The two scripts are cut out of the workflow file as the runner would get them and run here in a throw-away repository
   with its own bare `origin`. Stand-ins (a folder put first in PATH): `git` hands everything to the real git, only the
   push to github.com with the job's token goes to that bare repository instead (or fails, JOBPUSH=fail); `gh` writes
   down how it was called, answers the list of comments from a file (one line per comment, as the step's `--jq` prints
   them) and keeps the text of a new comment. No browser, no network."""
import json, os, pathlib, shutil, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
YML = ROOT / '.github' / 'workflows' / 'claude.yml'
KEEP, ANSWER = 'Keep unpushed work on the branch', "Bring the bot's answer into the issue when the bot could not"
MARK = '<!-- somo-run-answer -->'
BRANCH, RUN, REPO = 'claude/issue-7-20261211-1000', '4242', 'someone/somo'
UNFINISHED = 'Unfinished work, kept when the run ended'

def script(name):
    """The `run: |` text of one step, without the indentation of the file."""
    lines = YML.read_text(encoding='utf-8').split('\n')
    i = lines.index('      - name: ' + name)
    end = next((k for k in range(i + 1, len(lines)) if lines[k].startswith('      - ') or (lines[k].strip() and not lines[k].startswith('      '))), len(lines))
    j = next(k for k in range(i, end) if lines[k] == '        run: |')
    body = []
    for l in lines[j + 1:end]:
        if l.strip() and not l.startswith(' ' * 10): break
        body.append(l[10:])
    s = '\n'.join(body)
    assert s.strip() and '${{' not in s, 'workflow expressions belong in `env:`, so the script can be run here'
    return s

def sh(cwd, *cmd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True); assert r.returncode == 0, (cmd, r.stderr)
    return r.stdout.strip()

class Run:
    """A repository as the runner has it when the bot's step has ended: `main` is on origin, the bot's branch is checked out."""
    def __init__(self, tmp):
        self.tmp, self.origin, self.w, self.bin = tmp, tmp / 'origin.git', tmp / 'work', tmp / 'bin'
        self.git = shutil.which('git'); self.bin.mkdir()
        (self.bin / 'git').write_text(f'''#!/bin/bash
for a in "$@"; do case "$a" in https://x-access-token:*@github.com/*)
  echo "job-push $*" >> "$LOG"; [ "$JOBPUSH" != fail ] || {{ echo "remote: rejected" >&2; exit 1; }}
  exec "{self.git}" push -q "{self.origin}" "${{@: -1}}" ;; esac; done
exec "{self.git}" "$@"
''')
        (self.bin / 'gh').write_text('''#!/bin/bash
echo "gh $*" >> "$LOG"; [ "$GH" != fail ] || { echo "gh: HTTP 401" >&2; exit 1; }
for a in "$@"; do case "$a" in body=@*) cp "${a#body=@}" "$POSTED" ;; esac; done
case " $* " in *" POST "*) echo '{}' ;; *) cat "$COMMENTS" 2>/dev/null ;; esac
''')
        for f in ('git', 'gh'): (self.bin / f).chmod(0o755)
        sh(tmp, self.git, 'init', '-q', '--bare', str(self.origin))
        sh(tmp, self.git, 'init', '-q', '-b', 'main', str(self.w))
        for k, v in (('user.name', 'test'), ('user.email', 'test@example.org'), ('commit.gpgsign', 'false')): self.g('config', k, v)
        (self.w / 'src').mkdir(); (self.w / 'review').mkdir()
        (self.w / 'src' / 'data_community.js').write_text('generated\n'); (self.w / 'review' / 'community-report.md').write_text('generated\n')
        (self.w / 'app.js').write_text('one\n')
        self.g('add', '-A'); self.g('commit', '-q', '-m', 'main'); self.g('remote', 'add', 'origin', str(self.origin)); self.g('push', '-q', 'origin', 'main')
        self.main = self.g('rev-parse', 'HEAD'); self.g('checkout', '-q', '-b', BRANCH)
        self.log, self.out, self.posted, self.comments = tmp / 'log', tmp / 'github-output', tmp / 'posted.md', tmp / 'comments'
        self.log.write_text(''); self.out.write_text('')

    def g(self, *a): return sh(self.w, self.git, *a)
    def bot_commits(self, push=False):
        (self.w / 'app.js').write_text('two\n'); self.g('commit', '-q', '-am', 'The sheet waits (Fixes #7)')
        if push: self.g('push', '-q', 'origin', BRANCH)
    def remote(self): return sh(self.tmp, self.git, 'ls-remote', '--heads', str(self.origin), BRANCH).split('\t')[0]
    def run(self, name, **env):
        e = {**os.environ, 'PATH': '%s:%s' % (self.bin, os.environ['PATH']), 'LOG': str(self.log), 'GITHUB_OUTPUT': str(self.out),
             'GITHUB_SHA': self.main, 'GITHUB_REPOSITORY': REPO, 'GITHUB_RUN_ID': RUN, 'GH_TOKEN': 'job-token', 'RUNNER_TEMP': str(self.tmp),
             'POSTED': str(self.posted), 'COMMENTS': str(self.comments), 'BOT': 'success', 'ISSUE': '7', **env}
        for k in ('OUT', 'REVIEW', 'JOBPUSH', 'GH'):
            if k not in env: e.pop(k, None)
        f = self.tmp / 'step.sh'; f.write_text(script(name))
        r = subprocess.run(['bash', '--noprofile', '--norc', '-e', str(f)], cwd=self.w, env=e, capture_output=True, text=True, timeout=60)
        return r, self.out.read_text(), self.log.read_text()
    # what the bot's session left on the runner
    def execution(self, tried=None, result='Done. All tests pass.'):
        d = [{'type': 'system', 'subtype': 'init'}]
        for b in tried or []: d.append({'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'updating'}, {'type': 'tool_use', 'name': 'mcp__github_comment__update_claude_comment', 'input': {'body': b}}]}})
        if result is not None: d.append({'type': 'result', 'subtype': 'success', 'is_error': False, 'result': result})
        (self.tmp / 'claude-execution-output.json').write_text(json.dumps(d), encoding='utf-8')
    def issue_has(self, *bodies):
        self.comments.write_text(''.join(json.dumps(['claude[bot]', b]) + '\n' for b in bodies), encoding='utf-8')

CHECKLIST = f'Working… <img src="spinner.gif" />\n\n- [x] Read the issue\n- [ ] Build, tests, commit, push\n\n[View job run](https://github.com/{REPO}/actions/runs/{RUN})'
FINISHED = f"**Claude finished @someone's task in 36m 19s** —— [View job](https://github.com/{REPO}/actions/runs/{RUN})\n\nBuilt as the issue says."

# ---- "Keep unpushed work on the branch" ----

def test_a_run_that_pushed_by_itself_goes_to_the_review_as_before(tmp_path):
    t = Run(tmp_path); t.bot_commits(push=True)
    r, out, log = t.run(KEEP)
    assert r.returncode == 0 and out == f'branch={BRANCH}\n' and 'job-push' not in log, (r.stdout, r.stderr, out, log)

def test_a_finished_run_that_could_not_push_is_pushed_with_the_jobs_token_and_reviewed(tmp_path):
    """the case of #276: the bot's step ended with success, its own commit is the last one, only its push was refused"""
    t = Run(tmp_path); t.bot_commits()
    assert t.remote() == ''
    r, out, log = t.run(KEEP)
    assert r.returncode == 0, r.stderr
    assert t.remote() == t.g('rev-parse', 'HEAD') and log.count('job-push') == 1
    assert out == f'branch={BRANCH}\n', 'no review for a finished run that outlived its access: ' + r.stdout
    assert '::notice::' in r.stdout and '::warning::' not in r.stdout
    assert UNFINISHED not in t.g('log', '-1', '--format=%s')

def test_generated_files_alone_are_not_unfinished_work(tmp_path):
    t = Run(tmp_path); t.bot_commits()
    (t.w / 'src' / 'data_community.js').write_text('built again\n'); (t.w / 'review' / 'community-report.md').write_text('built again\n')
    r, out, _ = t.run(KEEP)
    assert out == f'branch={BRANCH}\n' and t.g('log', '--format=%s', 'origin/main..HEAD').count('\n') == 0, r.stdout

def test_work_left_uncommitted_is_kept_without_a_review(tmp_path):
    for bot in ('success', 'failure', 'cancelled'):
        d = tmp_path / bot; d.mkdir(); t = Run(d); t.bot_commits(push=True)
        (t.w / 'app.js').write_text('three, not committed\n'); (t.w / 'new.js').write_text('new\n')
        r, out, log = t.run(KEEP, BOT=bot)
        assert r.returncode == 0 and out == '', (bot, r.stdout, out)
        assert UNFINISHED in t.g('log', '-1', '--format=%s') and t.remote() == t.g('rev-parse', 'HEAD') and 'job-push' in log, bot
        assert '::warning::Unpushed work kept' in r.stdout, bot

def test_a_run_that_failed_keeps_its_commit_without_a_review(tmp_path):
    for bot, push in (('failure', False), ('cancelled', False), ('failure', True)):
        d = tmp_path / (bot + str(push)); d.mkdir(); t = Run(d); t.bot_commits(push=push)
        r, out, log = t.run(KEEP, BOT=bot)
        assert r.returncode == 0 and out == '' and t.remote() == t.g('rev-parse', 'HEAD'), (bot, push, r.stdout)
        assert ('job-push' in log) == (not push) and ('::warning::Unpushed work kept' in r.stdout) == (not push), (bot, push)

def test_nothing_committed_or_another_branch_does_nothing(tmp_path):
    a = tmp_path / 'a'; a.mkdir(); t = Run(a)
    r, out, log = t.run(KEEP)
    assert r.returncode == 0 and out == '' and log == '' and t.remote() == '', r.stdout
    b = tmp_path / 'b'; b.mkdir(); t = Run(b); t.g('checkout', '-q', 'main'); (t.w / 'app.js').write_text('changed on main\n')
    r, out, log = t.run(KEEP)
    assert r.returncode == 0 and out == '' and log == '' and t.g('rev-parse', 'HEAD') == t.main, r.stdout

def test_a_refused_push_with_the_jobs_token_warns_and_starts_no_review(tmp_path):
    t = Run(tmp_path); t.bot_commits()
    r, out, _ = t.run(KEEP, JOBPUSH='fail')
    assert r.returncode == 0 and out == '' and t.remote() == '' and '::warning::Could not push' in r.stdout, (r.stdout, r.stderr)

# ---- "Bring the bot's answer into the issue when the bot could not" ----

ANSWER_TEXT = 'Built as the issue says, with one deviation: the bar waits 0.8 s.\n\nOpen question: should @claude also guard the menu?'

def test_a_bot_comment_that_says_finished_gets_no_second_answer(tmp_path):
    t = Run(tmp_path); t.execution([ANSWER_TEXT]); t.issue_has(FINISHED)
    r, _, log = t.run(ANSWER, REVIEW=BRANCH)
    assert r.returncode == 0 and 'POST' not in log and not t.posted.exists(), (r.stdout, r.stderr)

def test_the_answer_of_a_run_that_outlived_its_access_is_written_into_the_issue(tmp_path):
    t = Run(tmp_path); t.execution(['- [x] first step', ANSWER_TEXT], result='Finished: see my comment.')
    older = FINISHED.replace(RUN, '4000')            # an earlier run in the same issue did finish: it does not count
    t.issue_has(older, CHECKLIST)
    r, _, log = t.run(ANSWER, REVIEW=BRANCH)
    assert r.returncode == 0 and f'-X POST repos/{REPO}/issues/7/comments' in log, (r.stdout, r.stderr, log)
    body = t.posted.read_text(encoding='utf-8')
    assert body.startswith(MARK + '\n') and f'/actions/runs/{RUN}' in body and f'`{BRANCH}`' in body
    assert 'with one deviation: the bar waits 0.8 s.' in body and 'Finished: see my comment.' in body and '- [x] first step' not in body
    assert 'goes to the independent review' in body
    assert 'should `@claude` also guard' in body and '@claude' not in body.replace('`@claude`', ''), 'a bare @claude would start a run'

def test_without_a_review_the_answer_says_so_and_a_final_message_alone_is_enough(tmp_path):
    t = Run(tmp_path); t.execution(result='I could not finish: `@claude` needs a decision on the bar.'); t.issue_has(CHECKLIST)
    r, _, _ = t.run(ANSWER)
    body = t.posted.read_text(encoding='utf-8')
    assert r.returncode == 0 and 'no review started' in body and 'goes to the independent review' not in body
    assert "The run's final message" in body and 'needs a decision on the bar' in body and '``@claude``' not in body

def test_a_very_long_answer_is_cut_to_fit_one_comment(tmp_path):
    t = Run(tmp_path); t.execution(['word ' * 20000]); t.issue_has(CHECKLIST)
    r, _, _ = t.run(ANSWER, REVIEW=BRANCH)
    body = t.posted.read_text(encoding='utf-8')
    assert r.returncode == 0 and len(body) < 65000 and 'cut here by the workflow' in body

def test_nothing_to_write_or_no_way_to_write_never_fails_the_job(tmp_path):
    a = tmp_path / 'a'; a.mkdir(); t = Run(a); t.issue_has(CHECKLIST)                      # no execution file
    r, _, log = t.run(ANSWER); assert r.returncode == 0 and 'POST' not in log, r.stderr
    b = tmp_path / 'b'; b.mkdir(); t = Run(b); t.execution([ANSWER_TEXT]); t.issue_has(CHECKLIST)   # no issue number
    r, _, log = t.run(ANSWER, ISSUE=''); assert r.returncode == 0 and log == '', r.stderr
    c = tmp_path / 'c'; c.mkdir(); t = Run(c); t.execution([ANSWER_TEXT]); t.issue_has(CHECKLIST)   # the token may not read or write
    r, _, _ = t.run(ANSWER, GH='fail'); assert r.returncode == 0 and '::warning::' in r.stdout and not t.posted.exists(), (r.stdout, r.stderr)
    d = tmp_path / 'd'; d.mkdir(); t = Run(d); t.execution(result=None); t.issue_has(CHECKLIST)      # the session left no answer
    r, _, log = t.run(ANSWER); assert r.returncode == 0 and 'POST' not in log, r.stderr

def test_the_reviewer_reads_the_written_answer_as_the_builders_comment():
    """tools/review_prepare.sh takes the last comment of claude[bot], or of the workflow when it starts with the same mark"""
    prep = (ROOT / 'tools' / 'review_prepare.sh').read_text(encoding='utf-8')
    assert MARK in script(ANSWER) and f'startswith("{MARK}")' in prep and 'github-actions[bot]' in prep

def test_the_answer_step_runs_only_after_a_bot_step_that_succeeded_and_never_stops_the_job():
    y = YML.read_text(encoding='utf-8'); a = y.index('      - name: ' + ANSWER); step = y[a:y.index('\n  # The independent review', a)]
    assert "if: ${{ always() && steps.bot.conclusion == 'success' }}" in step and "<<'PY' || echo" in step
    assert y.index('      - name: ' + KEEP) < a and 'REVIEW: ${{ steps.keep.outputs.branch }}' in step
