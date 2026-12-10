# Pictures (issue #59)

- `noto/`: Noto Emoji by Google (Apache 2.0, `noto/LICENSE-Apache-2.0.txt`), only the pictures Somo shows, named by
  code points without FE0F (e.g. `1f9d1_1f3ff.svg`); `noto/index.json` maps each picture (with skin tone) to its file.
  Made with `python3 tools/vendor_pics.py <noto-emoji checkout>`; run it again after new words or pictures are added.
- `own/`: pictures drawn for Somo (illustrator), one file per item id, e.g. `own/ani_buffalo.svg`. Such a file replaces
  the Noto picture of that word, with no code change. CC BY-SA 4.0 unless the file says otherwise.
  A booklet page has an id too (`bk_<booklet>_<n>`, `n` counts the lines from 0): `own/bk_b06_0.svg` is the picture of
  that page, and the line then gets its picture task before the booklet. Which pages still need a picture, with a brief
  for each: `design/booklets/LIST.md` (#276, written by `python3 tools/booklet_pictures.py` from the built app and the
  hand-written briefs in `design/booklets/briefs.tsv`).

The app shows these files instead of the device's emoji (#59 step 2): `build.py` injects the maps `PICS`/`OWN` and writes
`manifest.json` (every file with `?v=fingerprint`, git-ignored) for the service worker, which keeps them offline.
`emo()` in `src/app_core.js` chooses `own/` first, then `noto/`, else the emoji text. Details: `docs/HANDOVER.md` section 3.
