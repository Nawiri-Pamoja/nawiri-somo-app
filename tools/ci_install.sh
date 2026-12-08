#!/usr/bin/env bash
# What a test or build job needs on a GitHub runner: ffmpeg (recording checks, #78; polishing in build.py)
# and the Python packages named as arguments.   Usage: bash tools/ci_install.sh pytest playwright fonttools
# Every download has a time limit and up to three tries, and says what it does. On 8 Dec 2026 three runs stood
# still in this step for more than 30 minutes without a line of output (`apt-get -qq`, `pip --quiet`); one of
# them was a deploy, which holds the "pages" queue: nothing a helper sent could go live until it ended.
set -u
try() {   # try <seconds> [sudo] <command …>
  local secs=$1 i; shift
  local run=(timeout --kill-after=10 "$secs" "$@")
  if [ "$1" = sudo ]; then shift; run=(sudo timeout --kill-after=10 "$secs" "$@"); fi   # the limit must own the command to stop it
  for i in 1 2 3; do
    echo "try $i (at most ${secs} s): $*"
    if "${run[@]}"; then return 0; fi
    echo "try $i failed or took too long"; [ "$i" = 3 ] || sleep $((i * 5))
  done
  return 1
}
if command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg is there: $(ffmpeg -version 2>/dev/null | head -1)"
else
  APT=(-o Acquire::Retries=2 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o DPkg::Lock::Timeout=60)
  try 120 sudo apt-get update "${APT[@]}" || echo "apt-get update did not finish: going on with the package lists of the runner"
  try 300 sudo apt-get install -y --no-install-recommends "${APT[@]}" ffmpeg || { echo "::error::ffmpeg could not be installed"; exit 1; }
fi
if [ $# -gt 0 ]; then
  try 180 python -m pip install --disable-pip-version-check --progress-bar off --timeout 20 --retries 2 "$@" || { echo "::error::pip could not install: $*"; exit 1; }
fi
