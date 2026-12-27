#!/usr/bin/env bash
# The pause switch: turns an assembled site into one page, "Somo is paused" (site/paused.html).
#   tools/pause_site.sh _site        called by .github/workflows/deploy.yml while the file PAUSED is in the repository
# Taking the site down would not reach a device that has Somo: its service worker goes on showing the kept copy. A new
# sw.js (every commit has its own VERSION) with this page as index.html replaces that copy the next time the device is
# online. What Somo keeps on the device (progress, unsent work, recordings) is not touched, and the media cache stays
# (AUDIO in sw.js was set before), so after the pause nothing is downloaded twice.
# Published while paused: this page, sw.js, the manifest, the icons, an empty list of recordings (sw.js installs only
# if every file of its SHELL is there). No recordings, no pictures, no review queue.
# To end the pause: delete PAUSED on main. Recordings and work on the devices come back with the app.
set -euo pipefail
site=${1:?usage: tools/pause_site.sh <site folder>}
here=$(cd "$(dirname "$0")/.." && pwd)
test -f "$site/sw.js" && test -f "$site/index.html" || { echo "::error::$site is not an assembled site"; exit 1; }
rm -rf "$site/audio" "$site/pics" "$site/review"
mkdir -p "$site/audio"
echo '{}' > "$site/audio/manifest.json"
cp "$here/site/paused.html" "$site/index.html"
echo "::notice::PAUSED: the site shows only “Somo is paused”."
