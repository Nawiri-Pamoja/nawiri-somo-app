#!/usr/bin/env bash
# Browser for the tests on GitHub Actions.
# The runners already have Google Chrome: use it (no download, nothing that can time out).
# Only if it is missing, install Playwright's Chromium – up to three tries, because the Ubuntu
# package servers sometimes drop connections ("Failed to fetch … Resource temporarily unavailable").
set -u
if command -v google-chrome >/dev/null 2>&1; then
  echo "CHROME=$(command -v google-chrome)" >> "${GITHUB_ENV:-/dev/null}"
  echo "using $(google-chrome --version)"
  exit 0
fi
for i in 1 2 3; do
  python -m playwright install --with-deps chromium && exit 0
  echo "try $i failed, waiting …"; sleep 30
done
exit 1
