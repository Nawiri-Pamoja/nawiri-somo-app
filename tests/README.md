# Tests

```
pip install pytest playwright fonttools          # and Node 22 for the Worker tests
python -m playwright install chromium
python -m pytest -q tests          # about 3 minutes
```

| File | What it checks |
|---|---|
| `test_lessons.py` | every lesson of the path plays to the end in both directions; every reading booklet only uses letters taught before it |
| `test_lesson_size.py` | #34: word, phrase and sentence lessons of C have at most 4 items, of D/E 6, of F/G 8, no split part fewer than 3; every item of the old `PATH_SPEC` ranges is on the path once, in order; generated 5 times, C ≤ 22 screens, D/E ≤ 28, F/G ≤ 31 (without re-asks); a split C lesson shows choices from outside the lesson (no solving by elimination) |
| `test_answer_layout.py` | #31: a tap on a choice (picture choice, first sound, true/false, story question) moves nothing on a 360×740 screen: feedback line and ▶ keep their place from the start |
| `test_prompt_letter.py` | #112: the big handwriting letter of a prompt card (first sound, capitals, find the letter) stays inside the white card for every letter of `LIT_SEQ` and every capital, ascenders, the apostrophe of ng' and descenders included, at 320 and 360 px |
| `test_kid_pictures.py` | #25: stage-B reading, first-sound, review and `read`-level game tasks use only clear pictures (no digits, small words, time, maths, computer, no picture shared by two Dholuo words; the data flag `kid` overrides); a letter with too few clear words still builds |
| `test_lookalike_pics.py` | #116: two pictures of one look-alike group (`PIC_LOOKALIKE`) never share a task: every lesson of the English path, reviews and both games at B, B2, C, D; the groups are real ids; too few choices drop the task, read-level choices stay clear and readable |
| `test_numbers_stage_a.py` | #26: before its NUM lesson a child sees the numbers 1–10 as dots, not digits (stage-A lessons, review, two players; only dots around dots); digits come with the NUM lessons, started at C or learning Dholuo; the dots fit a 320 px screen |
| `test_pictures.py` | #59: every stage A/B word picture is an `<img>` from `pics/noto/` (darkest skin tone file for people, `alt` = English word) and loads; a picture without a file, digits and ½ stay text, a file that cannot load turns back into the emoji; profile animals (main menu, ring, header, bottom bar, Me) are files; the build writes `PICS` and `pics/manifest.json` (right fingerprints), never inlines the SVGs; a file in `pics/own/` wins (also for built sentences); pictures load offline after the first visit; no card grows at 320 px |
| `test_writing.py` | tracing accepts correct and shaky strokes; wrong direction, scribbles and writing off the lines are caught |
| `test_writing_check.py` | every glyph (a–z, A–Z, 0–9) at the guided, dots and free level: correct, shaky and resized writing is accepted, wrong direction and mirror letters are caught, m/r/g/M/N/5 in one movement pass but not backwards (#84); known weaknesses of the check (o for a, colouring in, other letters) are strict `xfail` tests with their issue |
| `test_reading_check.py` | #110: no ⭐ on the reading-check result; 10 wrong answers at the start end a part (one right answer does not), a stopped letters part skips the others; fast taps → “maybe guessed” only on the Learners page; “not yet: …” lists missed letters in path order (at most 8); “📏 due” after 4 weeks; old stored checks still show |
| `test_course.py` | 2-star mastery rule (and the way out after 3 tries), letters in the daily review, the timed reading check, answers counted per skill (#64) |
| `test_contributions.py` | two helper devices export → merge → build → a fresh device gets corrections, new words, voices and the thank-you list; works offline; an update downloads only the changed recording |
| `test_guide.py` | the helper guide (HELPERS.md) is built into the app and opens offline |
| `test_nav_feedback.py` | Android back button, the contribution menu in a lesson (sum gate, word sheet and back, something else, quick edit, outbox and back), helper-area feedback, notes in the review screen (forward, make an issue), a super-helper device locks when the learner changes and asks for the PIN before sending |
| `test_profile_name.py` | #132: a new profile's name is required, on its own step (animal → name → way in): ▶ or Enter with an empty or blank name stays and shows the ✏️ bubble (▶ does not move, typing hides it, a re-render keeps it), ‹ from the ways in keeps the name, the profile gets the name; ✎ Rename refuses an empty name; fits 320 px |
| `test_instructions.py` | #135: every `ins_*` line has English and no Dholuo in the data; every task the course and the reading check build has a line; with a faked Dholuo recording the first `a>p` task plays `ins_tap_pic` once (the word waits), a tap stops it, the second does not, the hint symbol plays it again; without a recording a learner of English hears nothing (plain hint symbol), a learner of Dholuo the English line; the reading check plays only on part screens; recorder scope “Instructions” (write the Dholuo first, then record), the count in the helper area; 🔊 on the start screens plays (Dholuo, then English) and does not choose the card; the cards fit 320 px |
| `test_learners_way.py` | Learners page (#131): the way in (🐣 Achako / 📖 Anyalo somo / 🔁 I speak English) on its own line under the numbers, one line at 320 px; “1 lesson”, “1 word” |
| `test_header_adults.py` | header (logo → main menu, 🔥 🌱 ☀️ inside a profile, ⚙ with 🔔 badge, fits 320 px), the ⚙ menu (#66: Helpers with settings · Learners behind the sum, with ⋯ rename/animal/delete · What things mean without a gate), “Me” only for the child, no dead end on any screen, the back key ends helper mode only when it leaves the Helpers page |
| `test_checks.py` | automatic checks (#78): synthetic clips (silence, 0.1 s, 30 s, clipped, normal) get the right flag; a super-helper's silent clip waits in the queue with `warn`, her normal one is live; text with links/digits; ⚠ on the review screen (recording checks need ffmpeg, skipped without) |
| `test_review.py` | review rules: normal helpers wait, super-helpers of the right language go live and decide, superseded suggestions drop, hand uploads; what became of notes (`done` in the queue, closed issues from fake `gh` output, #79) |
| `test_note_answers.py` | #79: sent notes stay in “Your notes” as ⏳, the published `done` turns them into ✓ / 👀 with one toast, the app's note id equals the build's, no queue request without notes waiting |
| `test_keep_recordings.py` | #100: `navigator.storage.persist()` (stubbed) asked in the helper area and after keeping a recording, no error without `navigator.storage`; “⚠ Send soon” only when the storage is not kept or nearly full; “📤 Send now” in the recorder at 30 unsent recordings, not at 29, not offline |
| `test_worker.py` | the receiving Worker alone (`worker/test_worker.mjs`): roles, limits, CORS, errors |
| `test_send.py` | the full path with the real Worker: send on mobile data / offline → Dholuo and English super-helpers review (A/B recordings) → only approved things go live |

`.github/workflows/tests.yml` runs them on every push and pull request. `CHROME=/path/to/chrome` uses an installed browser.
`js/play_all.js` is the lesson player used by `test_lessons.py`.
