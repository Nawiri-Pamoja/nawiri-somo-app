# Somo – handover for developers and coding agents (version 4.3, 29 Nov 2026)

Written by the agent that designed and built the app with Philipp (Nawiri Pamoja). Read this before changing anything.
Content, pedagogy and Dholuo questions are discussed in the claude.ai project “Nawiri Dholuo <> English App”;
code, tests and deployment happen here.

## 1. What Somo is
A free, offline learning app (installable web app) for Luo children in Boro, Siaya County, Kenya, who speak only Dholuo.
It takes them from first listening to reading and writing in Dholuo, then to everyday English and the English needed
for the internet café the NGO is building. It also works the other way round (English speakers learn Dholuo).
Live at https://somo.nawiri-pamoja.org (GitHub Pages). Users are children on cheap Android phones and tablets,
often without internet, often without an adult nearby. For some, this is the only way they will learn to read.

## 2. Repository map
```
src/                 the app (concatenated into one index.html by build.py)
  logo.js            logo as data URI
  data_hand.js       school-font strokes (A–Z, a–z, 0–9, punctuation) + pre-writing shapes. Source of the font AND of tracing
  data_words.js      ~680 words in topics: "picture|English|Dholuo"
  data_talk.js       phrases, sentences, plurals, sentence patterns, dialogues, stories
  data_read.js       letter order, key words, capitals, digits, English phonics, sight words, the learning path (PATH_SPEC)
  data_books.js      32 reading booklets (Dholuo), placed automatically by the letters they need
  data_community.js  GENERATED from contributions/ – never edit by hand
  app_core.js        content index (ITEMS), storage, sound, skin tone, path generation, progress, mastery
  app_session.js     lesson runner + generic exercises (meet, pick, arr, match, say, type, q)
  app_write.js       handwriting engine (tracing), reading/writing course exercises, books, reading check
  app_views.js       screens (profiles, path, games, dictionary, me, helper area, recorder, export/import)
  app.css
build.py             merges contributions, builds the font, writes index.html (self-contained, ~215 KB)
tools/make_font.py   builds the NPHand font (WOFF) from data_hand.js
tools/merge_contributions.py   helpers' exports → src/data_community.js + audio/ + review/community-report.md
contributions/       what helpers exported from their devices (source of all community content, CC BY-SA)
sw.js                service worker (VERSION/AUDIO are set by the deploy workflow)
tests/               pytest + Playwright, ~3 minutes, see tests/README.md
.github/workflows/   deploy.yml (merge, build, publish), tests.yml
index.html, audio/*, audio/manifest.json, .cache/   generated, git-ignored
MD/                  Philipp's private notes, git-ignored
```

## 3. Architecture in short
- **One self-contained page.** No framework, no external requests. Everything (code, content, logo, font) is inlined.
  Offline after the first visit via `sw.js` (precaches the page and every published recording).
- **Items** (`ITEMS`): every word, phrase, sentence, syllable, letter, built sentence, booklet line has a stable `id`
  (e.g. `ani_dog`, `syl_ma`, `bk_b03_0`, `pat_this_ani_dog`). Kinds: `w` word, `p` phrase, `s` sentence, `syl` syllable,
  `abc` English letter, `sw` sight word, `lt` Dholuo letter (for review), `g` built sentence/name/question.
  **Never rename or reuse ids**: progress, recordings, corrections and helpers' exports are keyed by them.
- **Path** (`PATH`): generated at load time from `PATH_SPEC`, `LIT_SEQ`, `BOOKS`, `ABC_PAIRS`. Unit ids are stable
  (progress = `p.stars[unitId]`). Unit kinds: `L` listen, `PW` pre-writing, `LT` letter, `LR` review, `BK` booklet,
  `CAP` capitals, `NUM` digits, `FL` fluency, `EL` English letters, `CVC`, `SW` sight words, `W` words, `P` phrases,
  `S` sentences, `PAT` pattern drill, `DO` doing-words, `D` dialogue, `ST` story, `T` typing.
- **Exercises** (`EX[type]`): meet, pick (modes like `n>p` = known language → picture), arr (tiles: letters, syllables,
  words), match, say (record and listen), type, q (story question), write (tracing board), lintro, eintro, ch
  (generic choice: first sound, capitals, names, counting), find, blend, kb (on-screen keyboard), tf (true/false
  with picture), book, part (reading-check part screen).
- **Handwriting.** `data_hand.js` strokes (coordinates: 0 top line, 50 middle, 100 base, 150 descender) feed both
  `tools/make_font.py` (font) and `writer()` in app_write.js (tracing). Levels: 0 demo, 1 guided (start dot, arrows,
  stroke order, direction check), 2 dots, 3 free on four lines (shape + position checked), `copy` (self-compare).
- **Voices.** Recording (IndexedDB on the device, or shipped in `audio/`) always wins; otherwise device TTS for English
  (`S.set.entts`) and the Swahili voice for Dholuo (`S.set.sw`). Shipped files carry a fingerprint (`ext:hash` in the
  manifest, `?v=hash` in the URL), so updates only download changed recordings.
- **Storage.** `localStorage['np2']`: profiles, settings, local edits, added words, helper name/consent, device id,
  last export. IndexedDB `np_audio` / store `a`: recordings keyed `id|lang`. Nothing leaves the device except an
  explicit export by a helper. No accounts, no analytics, no tracking – keep it that way.
- **Skin tone.** `tone()` adds the darkest skin tone to every people/hand emoji (switchable in settings). Wrap new
  people/hand emoji in UI strings with `tone()`.
- **Community data.** `merge_contributions.py`: newest version per entry wins; disagreements, notes and helpers are
  listed in `review/community-report.md`; recordings are trimmed and loudness-normalised with ffmpeg.

## 4. Decisions and why (please keep unless there is a good reason)
- **Dholuo literacy first, then English.** Dholuo is written almost as spoken; children learn decoding with words they
  know, then transfer. Letter order `a m o t i k u n l e p r b d g w y ch s ny dh th ng' ng j h` was chosen so real
  picture words appear early.
- **Decodability is computed, not hand-curated.** Lessons, reviews and booklets only use words made of letters already
  taught. Helpers' corrections and new words automatically become reading material.
- **Picture-based checks work without audio.** Children know the Dholuo names of pictures, so first-sound and
  read-and-choose-the-picture tasks work even before recordings exist.
- **Mastery.** In stages B/B2 a lesson counts with 2 of 3 stars (stars: ≥90 % right = 3, ≥70 % = 2, else 1); after 3 tries
  it opens anyway – nobody gets stuck. “Tem kendo! 💪🏿” instead of failure.
- **Spaced repetition** for words and letters: box 0–6, intervals 0/1/2/4/8/16/32 days, right → up, wrong → down.
- **Reading check** modelled on EGRA (the Early Grade Reading Assessment used in Kenya): correct per minute for letter
  sounds, words, sentences, plus 4 spelling words. Stored per child with date.
- **Small letters before capitals** in early booklets on purpose (capitals are taught later).
- **Device-neutral wording:** say “device” (or “phone or tablet”), never just “tablet” – most users will have phones.
- **English UI labels are small and secondary**; children navigate by pictures. Dholuo UI text may be wrong – it is
  marked and checked by helpers like all content.
- **Uncertain Dholuo** is marked with a trailing `?` in the data files; helpers see those entries first.
- **Licences:** content and recordings CC BY-SA 4.0, code MIT, font SIL OFL 1.1. Helpers consent in the app before export.
- **Inclusion:** darkest skin tone, women in professions, a gender-neutral parent, a caring uncle, a story about two
  friends, a rainbow badge. Kept deliberately subtle (legal situation in Kenya); discuss before making it more explicit.

## 5. What the symbols and rewards mean
| | |
|---|---|
| 🌱 seeds | 5 + one per right answer per lesson; memory game +5, two-player win +10. Plant grows at 30 🌱, 120 🌿, 300 🪴, 700 🌳, 1500 🌳🍊, 3000 forest. “Pamoja” on the first screen adds up all children on the device (cooperation, not ranking). |
| 🔥 | days in a row with at least one lesson. Header and “Me”: current streak (0 once a day is missed); the bubble also tells the best streak. |
| ☀️ ●●● | today's goal: 3 lessons. |
| 🔁 N | words and letters due for review today; tap = review session (max 12, up to 4 letters). |
| ⭐ | stars, 1–3 per lesson (best result counts). |
| 📚 | “known well”: items in box ≥ 3, i.e. answered right on several different days. |
| ✅ | lessons done (at least one star). |
| Badges | first lesson; 10/50/100 lessons; 3/7/30 days in a row (🔥 ☄️ 🌈); 50/200/500 words known well; used the microphone 5×; played together (two-player); one per finished stage. |
The helper area has the same explanations (“What the symbols mean”).

**For children there are no text labels.** On “Me” the stats show only icon + number, badges only the icon. Tapping
any of them (also 🔥 and the plant in the header) opens a small speech bubble (`tip()` / `tipText()` in
`app_views.js`) with one short Dholuo line (marked `?` until checked) and a kid-friendly English sentence, e.g.
“You collected 16 stars in your lessons”, “Not yet: 7 days in a row. You can do it!”. Tap the bubble to close it.
Dholuo lines to check: *Iseyudo sulwe N! · Ing'eyo weche N maber! · Ndalo N maluwore! · Puonjri kawuono! ·
Isetieko puonj N! · Ipidho kodhi N! · Iyude! · Pok!* Idea for later: helpers record these lines so non-readers hear them.

**Sentence building (🧩):** word tiles carry no punctuation (`bare()` in `app_session.js`), so “you.” and “you?”
never compete. The end mark of the target sentence is shown fixed at the end of the answer line, and after a right
answer the full sentence with all punctuation is shown. Distractors are compared case-insensitively.

## 6. How to work here
- `pip install fonttools`, `python3 build.py`, open `index.html`. Run `python -m pytest -q tests` before every push.
- Every change that adds content must keep `tests/test_lessons.py` green (it plays every lesson).
- Never edit `src/data_community.js`, `index.html` or `audio/` by hand – they are generated.
- Keep `README.md` (public, English), `HELPERS.md` (for helpers in the village) and this file up to date.
- Small, reviewable pull requests. Philipp merges.

## 7. Known limitations
- No Dholuo content is checked by native speakers yet (93 entries explicitly unsure; all may contain mistakes).
- Syllable/word recordings do not exist yet; the Swahili TTS stand-in is rough.
- Tested in desktop/emulated mobile Chrome with simulated touch; not yet on real low-end devices with children.
- Emoji with skin tone may show squares on Android < 11 (switch exists).
- Progress lives only in the browser storage of one device; clearing browser data deletes it.

## 8. Tasks for a coding agent (in this order)
1. **Merge v4.2 and verify the deploy.** Actions green, live site works offline (airplane mode), voices counter in
   Helpers shows ✓. Clean up: `git rm --cached index.html audio/manifest.json`, `git rm tools/pack_to_audio.py` if still there.
2. **Make tests gate the deploy.** `tests.yml` already runs on push/PR. Make `deploy.yml` depend on tests passing
   (or run them inside the deploy job) so a broken build or a broken helper file never goes live.
3. **Independent review with fresh eyes** (report findings, fix what is clearly a bug):
   performance on low-end Android (2 GB RAM, Chrome), memory of the tracing canvas, IndexedDB/storage quota with
   thousands of recordings, service-worker update edge cases, export file size limits, accessibility (contrast,
   touch target sizes), readability of the dense code for future volunteers.
4. **Contribution review step** (see section 9).
5. **Aggregate reading checks:** include `p.checks` (anonymised: avatar + name chosen by the child) in the helper
   export and summarise them in `review/community-report.md` (per device, over time).
6. **Android APK** (Trusted Web Activity / Bubblewrap) for sharing by memory card or Bluetooth without internet.

## 9. Design idea: reviewing helpers' contributions before they go live
Helpers send export files (via WhatsApp etc.); Philipp uploads them to `contributions/`. Today the merge is automatic
(newest wins). For wider use, add a review step:
- **Uploads go through pull requests**, not straight to `main`. CI runs the merge in report mode and posts
  `community-report.md` as a PR comment.
- **Automatic sanity checks** in `merge_contributions.py`: recordings that are silent, too short (< 0.3 s) or too long
  (> 8 s), clipped; corrections that are empty, much longer than the original, contain digits/URLs/obvious English
  where Dholuo is expected, or change many entries in seconds; unknown device ids.
- **`contributions/decisions.json`** (proposed): explicit choices the merge honours, e.g.
  `{"reject": ["<entry-id>@<device>", "<id>|<lang>@<device>"], "prefer": {"<entry-id>": "<device>"}, "block_devices": ["…"]}`.
  A human or a reviewing agent resolves disagreements and pranks by editing this file in the PR.
- **A reviewing agent** (e.g. Claude Code GitHub Action on PRs touching `contributions/`) checks plausibility of text
  corrections against the original and the notes, proposes `decisions.json` entries, and leaves audio judgements to
  people (an agent cannot reliably judge a Dholuo recording). Trusted helpers/devices could be auto-approved.
- **On the device**, a trusted local reviewer (teacher) could get a “listen and approve” mode before exporting.
