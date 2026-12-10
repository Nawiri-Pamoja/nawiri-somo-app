#!/usr/bin/env bash
# What a test or build job needs on a GitHub runner: ffmpeg (recording checks, #78; polishing in build.py)
# and the Python packages named as arguments.   Usage: bash tools/ci_install.sh [--no-ffmpeg] pytest playwright fonttools
# Every download has a time limit and up to three tries, and says what it does. On 8 Dec 2026 three runs stood
# still in this step for more than 30 minutes without a line of output (`apt-get -qq`, `pip --quiet`); one of
# them was a deploy, which holds the "pages" queue: nothing a helper sent could go live until it ended.
#
# ffmpeg is the weak spot (#289: two deploys failed in two days): with the about 100 packages it depends on it is a
# download of 66 MB from Ubuntu's mirror in every job. So
# - a job that never calls ffmpeg does not install it (--no-ffmpeg; tests/groups.py says which part of the suite needs it);
# - FFMPEG_DEBS names a folder the workflow keeps between runs (.github/actions/ffmpeg-cache, one per runner image):
#   with packages in it they are installed from there, without any download; otherwise what is downloaded is put there;
# - a try that failed is followed by one that reads the package lists again and takes Ubuntu's own archive instead
#   of the runner's sources (9 Dec 2026: the mirror crawled, three tries of 300 s ran out; 10 Dec: a runner without
#   the Ubuntu archive among its sources, "Unable to locate package ffmpeg", and three tries against the same lists).
set -u
FF=${FFMPEG_BIN:-ffmpeg}     # the command that shows ffmpeg is there (another name only in tests/test_ci_install.py)
TMP=${TMPDIR:-/tmp}
run() {   # run <seconds> [sudo] <command …>: one try with a time limit
  local secs=$1; shift
  echo "(at most ${secs} s): $*"
  if [ "$1" = sudo ]; then shift; sudo timeout --kill-after=10 "$secs" "$@"; else timeout --kill-after=10 "$secs" "$@"; fi   # the limit must own the command to stop it
}
try() {   # try <seconds> [sudo] <command …>: up to three tries
  local i
  for i in 1 2 3; do
    echo -n "try $i "
    if run "$@"; then return 0; fi
    echo "try $i failed or took too long"; [ "$i" = 3 ] || sleep $((i * 5))
  done
  return 1
}
have_ffmpeg() { command -v "$FF" >/dev/null 2>&1 && "$FF" -version >/dev/null 2>&1; }
ffmpeg_apt() {   # ffmpeg_apt [more apt options …]: read the package lists, install; downloaded packages go to FFMPEG_DEBS
  local opt=(-o Acquire::Retries=2 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o DPkg::Lock::Timeout=60 "$@")
  if [ -n "$DEBS" ]; then sudo mkdir -p "$DEBS/partial"; opt+=(-o "Dir::Cache::archives=$DEBS" -o APT::Keep-Downloaded-Packages=true); fi
  run 120 sudo apt-get update "${opt[@]}" || echo "apt-get update did not finish: going on with the package lists that are there"
  run 300 sudo apt-get install -y --no-install-recommends "${opt[@]}" ffmpeg && have_ffmpeg
}
ffmpeg_install() {
  local i list=$TMP/somo-ubuntu-archive.list name key
  if [ -n "$DEBS" ] && ls "$DEBS"/*.deb >/dev/null 2>&1; then
    echo "ffmpeg from the packages kept from an earlier run ($(ls "$DEBS"/*.deb | wc -l) files in $DEBS): no download"
    if run 180 sudo dpkg -i "$DEBS"/*.deb > "$TMP/somo-dpkg.log" 2>&1 && have_ffmpeg; then return 0; fi
    tail -n 20 "$TMP/somo-dpkg.log"; echo "the kept packages did not install: downloading as without them"
  fi
  for i in 1 2 3; do
    echo "ffmpeg, try $i"
    if [ "$i" = 2 ] || [ -n "${FFMPEG_SECOND_WAY:-}" ]; then   # the second way: only Ubuntu's own archive, with fresh package lists (FFMPEG_SECOND_WAY=1: from the first try, to check it by hand)
      name=$(. "${OS_RELEASE:-/etc/os-release}" 2>/dev/null && echo "${VERSION_CODENAME:-}")
      if [ -n "$name" ]; then
        key=/usr/share/keyrings/ubuntu-archive-keyring.gpg; [ -f "$key" ] && key=" [signed-by=$key]" || key=
        printf "deb$key http://archive.ubuntu.com/ubuntu %s main universe\n" "$name" "$name-updates" "$name-security" > "$list"
        echo "this try takes Ubuntu's own archive, not the runner's sources:"; cat "$list"
        # only this list counts for the try; the lists of the runner's own sources stay where they are
        if ffmpeg_apt -o "Dir::Etc::sourcelist=$list" -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0; then return 0; fi
      elif ffmpeg_apt; then return 0; fi
    elif ffmpeg_apt; then return 0; fi
    echo "ffmpeg, try $i failed or took too long"; [ "$i" = 3 ] || sleep $((i * 5))
  done
  return 1
}
if [ "${1:-}" = --no-ffmpeg ]; then
  shift; echo "no ffmpeg in this job: nothing here calls it"
elif have_ffmpeg; then
  echo "ffmpeg is there: $("$FF" -version 2>/dev/null | head -1)"
else
  DEBS=${FFMPEG_DEBS:-}
  ffmpeg_install || { echo "::error::ffmpeg could not be installed"; exit 1; }
  echo "ffmpeg is installed: $("$FF" -version 2>/dev/null | head -1)"
  if [ -n "$DEBS" ]; then   # only the packages, readable for the step that keeps the folder
    sudo rm -rf "$DEBS/partial" "$DEBS/lock"; sudo chown -R "$(id -u):$(id -g)" "$DEBS"
    echo "kept for the next runs: $(ls "$DEBS" | wc -l) packages in $DEBS"
  fi
fi
if [ $# -gt 0 ]; then
  try 180 python -m pip install --disable-pip-version-check --progress-bar off --timeout 20 --retries 2 "$@" || { echo "::error::pip could not install: $*"; exit 1; }
fi
