# Pictures (issue #59)

- `noto/`: Noto Emoji by Google (Apache 2.0, `noto/LICENSE-Apache-2.0.txt`), only the pictures Somo shows, named by
  code points without FE0F (e.g. `1f9d1_1f3ff.svg`); `noto/index.json` maps each picture (with skin tone) to its file.
  Made with `python3 tools/vendor_pics.py <noto-emoji checkout>`; run it again after new words or pictures are added.
- `own/`: pictures drawn for Somo (illustrator), one file per item id, e.g. `own/ani_buffalo.svg`. Such a file replaces
  the Noto picture of that word, with no code change. CC BY-SA 4.0 unless the file says otherwise.

The app shows these files instead of the device's emoji (#59 step 2): `build.py` injects the maps `PICS`/`OWN` and writes
`manifest.json` (every file with `?v=fingerprint`, git-ignored) for the service worker, which keeps them offline.
`emo()` in `src/app_core.js` chooses `own/` first, then `noto/`, else the emoji text. Details: `docs/HANDOVER.md` section 3.
