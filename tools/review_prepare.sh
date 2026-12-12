#!/usr/bin/env bash
# Prepares the independent review of one finished `@claude` run (job `review` in .github/workflows/claude.yml).
# Runs in a checkout of the run's branch (full history, origin/main present). Everything here is measured by plain
# commands, not judged by a model; the reviewer reads the results in .review/:
#   issue.md            the issue (title, labels, text): what was asked
#   builder-comment.md  the builder's last comment in the issue: what it says it did, deviations, open questions
#   diff.patch          what was built (against the commit on main the branch started from)
#   measured.md         changed files; the new or changed tests against the OLD code (a fixed bug needs a test that
#                       failed before); the same tests 5 times on the branch (a test must not depend on luck); size
# Needs: BRANCH, GH_TOKEN, GITHUB_REPOSITORY; optional ISSUE (else taken from the branch name claude/issue-<n>-…).
# Writes for the workflow (GITHUB_OUTPUT): issue, model, builder, title, head, skip.
set -uo pipefail
out=.review; mkdir -p "$out"
say() { echo "$1=$2" >> "${GITHUB_OUTPUT:-/dev/null}"; }
py() { python3 "$@"; }

issue="${ISSUE:-}"
[ -n "$issue" ] || issue=$(printf '%s' "$BRANCH" | sed -n 's#^claude/issue-\([0-9][0-9]*\)-.*#\1#p')
case "$issue" in ''|*[!0-9]*) echo "::error::No issue number for the branch $BRANCH: start the review by hand with the issue number."; exit 1 ;; esac

# a pull request for this branch already exists (a later `@claude` comment on it): nothing to open, no second review
if [ -n "$(gh api "repos/$GITHUB_REPOSITORY/pulls?state=open&head=${GITHUB_REPOSITORY%%/*}:$BRANCH" --jq '.[0].number')" ]; then
  echo "::notice::A pull request for $BRANCH is already open: no review, the coordination checks the new commits."
  say skip 1; exit 0
fi

gh api "repos/$GITHUB_REPOSITORY/issues/$issue" > "$out/issue.json" || { echo "::error::Issue #$issue not found."; exit 1; }
# the builder's comments, and the answer the workflow wrote for a run that outlived its access (#298: its own comment
# stayed a checklist; the step "Bring the bot's answer into the issue" marks its comment with the first line below)
gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$issue/comments?per_page=100" --jq '.[] | select(.user.login == "claude[bot]" or (.user.login == "github-actions[bot]" and (.body | startswith("<!-- somo-run-answer -->")))) | .body + "\n<<<end of comment>>>"' > "$out/comments.txt" || true
py - "$out" "$issue" <<'EOF'
import json, pathlib, sys
out, n = pathlib.Path(sys.argv[1]), sys.argv[2]
d = json.loads((out / 'issue.json').read_text(encoding='utf-8'))
labels = [l['name'] for l in d.get('labels', [])]
(out / 'issue.md').write_text(f"# Issue #{n}: {d['title']}\n\nLabels: {', '.join(labels) or 'none'}\n\n{d.get('body') or ''}\n", encoding='utf-8')
c = [x.strip() for x in (out / 'comments.txt').read_text(encoding='utf-8').split('<<<end of comment>>>') if x.strip()]
(out / 'builder-comment.md').write_text((c[-1] if c else '(the builder left no comment in the issue)') + '\n', encoding='utf-8')
# the other model than the one that built (claude.yml: issues labelled `writing` are built by Fable, everything else by Opus)
fable = 'writing' in labels
(out / 'models.txt').write_text(('claude-opus-5-5 claude-fable-5-2' if fable else 'claude-fable-5-2 claude-opus-5-5') + '\n')
EOF
read -r model builder < "$out/models.txt"
rm -f "$out/issue.json" "$out/comments.txt" "$out/models.txt"

base=$(git merge-base origin/main HEAD) || { echo "::error::No common commit with main."; exit 1; }
head=$(git rev-parse HEAD)
if [ "$base" = "$head" ]; then echo "::notice::The branch $BRANCH has no commit of its own: nothing to review."; say skip 1; exit 0; fi
title=$(git log --reverse --format=%s "$base..$head" | grep -v '^Unfinished work' | head -n 1)
[ -n "$title" ] || title="Issue #$issue"
case "$title" in *"#$issue"*) ;; *) title="$title (#$issue)" ;; esac
git diff "$base" "$head" > "$out/diff.patch"
tests=$(git diff --name-only --diff-filter=AM "$base" "$head" -- 'tests/test_*.py' | tr '\n' ' ')
generated=$(git diff --name-only "$base" "$head" -- index.html src/data_community.js review/community-report.md pics/manifest.json audio/manifest.json | tr '\n' ' ')
workflows=$(git diff --name-only "$base" "$head" -- .github/workflows | tr '\n' ' ')
t0=$SECONDS

{
  echo "# Measured by the workflow (plain commands, no model)"
  echo
  echo "Branch \`$BRANCH\` at ${head:0:7}, started from main at ${base:0:7}; main is now at $(git rev-parse --short origin/main)."
  echo
  echo "## Changed files"
  echo '```'; git diff --stat "$base" "$head" | sed 's/ *$//'; echo '```'
  [ -z "$generated" ] || echo "**Generated files are in the diff (they must not be committed):** $generated"
  [ -z "$workflows" ] || echo "**Workflow files are in the diff (only the coordination changes them):** $workflows"
  echo
} > "$out/measured.md"

NP_NO_POLISH=1 python3 build.py > "$out/build.log" 2>&1 || { echo "**\`python3 build.py\` fails on the branch** (see build.log)." >> "$out/measured.md"; }
new_size=$(wc -c < index.html 2>/dev/null || echo 0)

if [ -z "$tests" ]; then
  { echo "## Tests"; echo "The change adds or changes **no test file** (\`tests/test_*.py\`)."; echo; } >> "$out/measured.md"
else
  # 1. the branch's tests on the old code: the whole tests/ folder of the branch on the sources of main
  old="${RUNNER_TEMP:-/tmp}/review-old-code"; rm -rf "$old"; git worktree prune
  git worktree add -q --detach "$old" "$base"
  rm -rf "$old/tests"; cp -r tests "$old/tests"
  ( cd "$old" && NP_NO_POLISH=1 python3 build.py > /dev/null 2>&1; timeout 600 python -m pytest -q -p no:cacheprovider $tests 2>&1 | tail -n 25 ) > "$out/tests-old-code.txt"
  old_size=$(wc -c < "$old/index.html" 2>/dev/null || echo 0)
  git worktree remove --force "$old" 2>/dev/null || true
  {
    echo "## New or changed test files"
    echo "\`$tests\`"
    echo
    echo "### On the old code (the branch's tests, the sources of main)"
    echo "A fixed bug or a new behaviour needs at least one test that fails here. Last line: **$(grep -E '(passed|failed|error|no tests ran)' "$out/tests-old-code.txt" | tail -n 1 | sed 's/^=* *//; s/ *=*$//')**"
    echo '```'; grep -E '^(FAILED|ERROR) ' "$out/tests-old-code.txt" | cut -c1-200 | head -n 20; echo '```'
    echo
    echo "### Five runs on the branch"
  } >> "$out/measured.md"
  # 2. five runs on the branch; no new run after 15 minutes
  : > "$out/tests-5x.txt"
  for i in 1 2 3 4 5; do
    if [ $((SECONDS - t0)) -gt 900 ]; then echo "- run $i: not started (15 minutes used up)" >> "$out/measured.md"; continue; fi
    echo "=== run $i" >> "$out/tests-5x.txt"
    timeout 600 python -m pytest -q -p no:cacheprovider $tests >> "$out/tests-5x.txt" 2>&1; rc=$?
    line=$(grep -E '(passed|failed|error|no tests ran)' "$out/tests-5x.txt" | tail -n 1 | sed 's/^=* *//; s/ *=*$//')
    [ "$rc" -ne 124 ] || line="stopped after 10 minutes"
    echo "- run $i: $line" >> "$out/measured.md"
  done
  echo >> "$out/measured.md"
  if [ "$old_size" -gt 0 ] && [ "$new_size" -gt 0 ]; then
    { echo "## Size"; echo "\`index.html\`: $old_size → $new_size bytes ($((new_size - old_size)) bytes; more than about 10,000 must be said in the pull request)."; echo; } >> "$out/measured.md"
  fi
fi
[ -n "$tests" ] || { [ "$new_size" -gt 0 ] && { echo "## Size"; echo "\`index.html\` on the branch: $new_size bytes."; echo; } >> "$out/measured.md"; }
git checkout -q -- src/data_community.js review/community-report.md 2>/dev/null || true     # rewritten by build.py

say issue "$issue"; say model "$model"; say builder "$builder"; say head "$head"
printf 'title=%s\n' "$title" >> "${GITHUB_OUTPUT:-/dev/null}"
echo "prepared: issue #$issue, reviewer $model, tests: ${tests:-none}"
