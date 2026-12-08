#!/usr/bin/env bash
# Opens the pull request for one reviewed `@claude` run and writes the reviewer's verdict into its text
# (job `review` in .github/workflows/claude.yml; runs after tools/review_prepare.sh and the reviewer).
# The reviewer (a model) only writes .review/verdict.md; everything on GitHub is done here, by plain commands:
# one pull request, its text, one label (`review-ok` or `review-findings`). No comment (comments send mails),
# nothing in other issues. The coordination tests the pull request together with the other open ones and sets
# `ready-to-merge`; Philipp merges.
# Needs: BRANCH, ISSUE, TITLE, HEAD (the commit that was reviewed), MODEL, BUILDER, RUN_URL, GH_TOKEN, GITHUB_REPOSITORY.
set -uo pipefail
out=.review; v="$out/verdict.md"; body="$out/pr-body.md"
sum="${GITHUB_STEP_SUMMARY:-/dev/null}"
name() { case "$1" in *fable*) echo "Fable" ;; *opus*) echo "Opus" ;; *) echo "$1" ;; esac; }

verdict=none
[ -s "$v" ] && case "$(head -n 1 "$v" | tr -d '\r*` ' | tr 'A-Z' 'a-z')" in verdict:ok) verdict=ok ;; verdict:findings) verdict=findings ;; esac
now=$(git ls-remote --heads origin "$BRANCH" | cut -f1)

{
  echo "Issue: #$ISSUE · built by the \`@claude\` run with $(name "$BUILDER"), reviewed by $(name "$MODEL") in a new session that has not seen the work before ([run]($RUN_URL))."
  echo
  case "$verdict" in
    ok)       echo "## Independent review: nothing that must be fixed before a merge" ;;
    findings) echo "## Independent review: findings to fix or decide before a merge" ;;
    *)        echo "## Independent review: not finished"; echo; echo "The reviewer left no verdict (out of time or steps, or it stopped). **This pull request is not reviewed.**" ;;
  esac
  echo
  # the verdict without its first line; a bare @claude would not start a run from a pull request text, but keep the rule
  [ -s "$v" ] && tail -n +2 "$v" | sed -E 's/(^|[^`])@claude/\1`@claude`/g'
  echo
  [ "$now" = "$HEAD" ] || echo "**The branch has moved since the review** (reviewed: ${HEAD:0:7}, now: ${now:0:7}): the newer commits are not reviewed."
  touched=$(git status --porcelain --untracked-files=no | grep -v -e ' src/data_community.js$' -e ' review/community-report.md$' | cut -c4- | tr '\n' ' ')
  [ -z "$touched" ] || echo "**The reviewer changed files in its own copy** ($touched): what it saw may differ from the branch. Nothing was pushed."
  echo
  echo "<details><summary>Measured by the workflow (plain commands, no model)</summary>"
  echo
  [ -s "$out/measured.md" ] && tail -n +2 "$out/measured.md"
  echo
  echo "</details>"
  echo
  echo "“Tests” (the whole suite) runs on this branch as its own check. The coordination tests this pull request together with the other open ones and sets \`ready-to-merge\`."
  echo
  echo "🤖 Generated with [Claude Code](https://claude.com/claude-code)"
} > "$body"

if ! url=$(gh api -X POST "repos/$GITHUB_REPOSITORY/pulls" -f base=main -f head="$BRANCH" -f title="$TITLE" -F body=@"$body" --jq .html_url 2> "$out/pr-error.txt"); then
  {
    echo "## The pull request could not be opened"
    echo '```'; cat "$out/pr-error.txt"; printf '%s\n' "$url"; echo '```'
    echo "If the message says that GitHub Actions is not permitted to create pull requests: Settings → Actions → General → Workflow permissions → “Allow GitHub Actions to create and approve pull requests” (for the organisation first, then for the repository)."
    echo "Until then the coordination opens the pull request by hand; the text it would have had:"
    echo
    cat "$body"
  } >> "$sum"
  echo "::error::The pull request for $BRANCH could not be opened: $(head -n 1 "$out/pr-error.txt")"
  exit 1
fi
num="${url##*/}"
label() { gh api -X POST "repos/$GITHUB_REPOSITORY/issues/$num/labels" -f "labels[]=$1" > /dev/null || echo "::warning::Could not set the label $1 on #$num."; }
case "$verdict" in
  ok)       label review-ok ;;
  findings) label review-findings ;;
  *)        echo "::warning::No verdict from the reviewer: pull request #$num is open without a review label." ;;
esac
{ echo "## Review of #$ISSUE: $verdict"; echo "Pull request: $url"; echo; [ -s "$v" ] && tail -n +2 "$v"; } >> "$sum"
echo "opened $url ($verdict)"
