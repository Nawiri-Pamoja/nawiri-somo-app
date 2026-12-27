# Somo – handover for developers and coding agents (version 5.9, 1 Dec 2026)

Written by the agent that designed and built the app with Philipp (Nawiri Pamoja). Read this before changing anything.
Content, pedagogy and Dholuo questions are discussed in the claude.ai project “Nawiri Dholuo <> English App”;
code, tests and deployment happen here.

## 0. Current phase: no learners yet (Dec 2026)
No child uses Somo yet. Until Philipp says otherwise, **learners' progress does not need to be kept**.

**Free to change:**
- Units can be split, merged, reordered or given new ids.
- The path can be restructured.
- The progress data in `np2` (stars, seeds, review schedule, profiles) can change format. No migration is needed.

Old stored progress may simply be reset. It must not crash the app.

**Still binding:**
- **Item ids** are never renamed or reused. Recordings, corrections and helpers' contributions already exist and depend on them.
- **Helpers' work on the device** is never lost: unsent edits, added words, recordings and notes, the super-helper key and the PIN.
  **One deliberate exception** (#314, decided by Philipp, 12 Dec 2026): a guest's recording in the guest box (`np_guest`)
  of a super-helper's device for Dholuo is in no backup file and no send until she has listened to it and kept it. The box
  holds voices nobody has listened to yet, and a file can end up in the public repository; until then such a recording
  exists only on this device. Section 4, “The guest door”.
- **The contribution formats** (what the app sends, `contributions/`, `review/queue.json`) stay compatible.

When real learners start, Philipp will say so. This section is then removed, and unit ids become stable again.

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
  data_ins.js        spoken instructions (#135): one line per start screen and kind of exercise, English only (items ins_<key>)
  data_community.js  GENERATED from contributions/ – never edit by hand
  app_core.js        content index (ITEMS), storage, sound, skin tone, path generation, progress, mastery
  app_session.js     lesson runner + generic exercises (meet, pick, arr, match, say, type, q)
  app_write.js       handwriting engine (tracing), reading/writing course exercises, books, reading check
  app_views.js       header, screens (profiles, path, games, dictionary, me, ⚙ side menu: helpers/learners/legend, recorder, export/import)
  app_send.js        "Send" + outbox (what will be sent), super-helper keys + PIN, review queue (only var/function at top level)
  app_nav.js         Android back button (one extra history entry, backTarget()), contribution menu “✎ Jokony” in lessons
  app.css
HELPERS.md           guide for village helpers; build.py also converts it to HTML (GUIDE) – shown offline in Helpers → 📖
build.py             merges contributions, builds the font, writes index.html (self-contained, ~400 KB)
tools/make_font.py   builds the NPHand font (WOFF) from data_hand.js
tools/merge_contributions.py   contributions → review rules → src/data_community.js + audio/ + review/queue.json + report
tools/check.json     the numbers of the automatic recording checks (#78): read by merge_contributions.py and, via build.py (CHECK), by the app (#136)
tools/ui_icons.py    design/icons/ui/*.svg → the inline control icons UI for icon('name') (#58)
tools/make_key.py    makes a super-helper key (link + line for the Worker variable SUPER_KEYS)
tools/booklet_pictures.py   the list of booklet pictures for the illustrator (#276): built app + design/booklets/briefs.tsv → design/booklets/LIST.md
tools/review_*       the independent review of a finished `@claude` run (section 6): review_prepare.sh measures, review_shot.py takes photos of a screen at fixed window sizes, review_pr.sh opens the pull request
tools/ci_*.sh        what a job on GitHub installs: ci_install.sh (ffmpeg and Python packages; every download with a time limit, three tries and visible output), ci_browser.sh (Chrome for the tests)
                     ffmpeg (#289; its download, 66 MB with about 100 packages, stopped a deploy on 9 and on 10 Dec 2026): only where it is
                     called (`--no-ffmpeg` for the parts of the suite that run no file of `FFMPEG` in tests/groups.py; the builds of
                     deploy.yml and inbox.yml need it), from the packages kept between runs when there are any (`FFMPEG_DEBS`,
                     .github/actions/ffmpeg-cache: GitHub's cache, one set per runner image version; `dpkg -i`, no download), and
                     after a failed try once from Ubuntu's own archive with fresh package lists (`archive.ubuntu.com`)
contributions/       inbox/ (sent from the app), unreviewed/ (hand-uploaded, untrusted), other folders (maintainer, trusted)
pics/                learning pictures as files (#59): noto/ (Noto emoji, tools/vendor_pics.py), own/<item id>.svg (illustrator), README.md
worker/              the receiving Cloudflare Worker for "Send" + tests + local dev server (README.md = setup)
config.json          Worker address (sendUrl) and review queue URL – injected as CONFIG by build.py
sw.js                service worker (VERSION/AUDIO are set by the deploy workflow)
tests/               pytest + Playwright, ~24 minutes on one machine, ~9 on GitHub in four parts, see tests/README.md
.github/workflows/   suite.yml (all tests in four parallel jobs, one per part of tests/groups.py, #270; called by the next
                     three) · deploy.yml (only from main · job build: merge, build, upload · job parts: the tests, beside
                     it · job deploy: publish when both are green, retries once) · tests.yml (job parts, then the check
                     `test`: green only when every part is; not for `inbox/` pull requests, #209) · inbox.yml (job check:
                     validate, build · job parts, beside it · job merge, when both are green: merge each send, start the
                     deploy, issues) · claude.yml (`@claude` runs and their review; the bot runs its new and neighbouring tests, the review starts the whole suite, #310)
.github/actions/     ffmpeg-cache (used by suite.yml, deploy.yml and inbox.yml before their install step; see tools/ci_*.sh above)
index.html, audio/*, audio/manifest.json, pics/manifest.json, review/queue.json, review/audio/, .cache/   generated, git-ignored
MD/                  Philipp's private notes, git-ignored
```

## 3. Architecture in short
- **One self-contained page.** No framework, no external requests. Everything (code, content, logo, font) is inlined,
  except recordings and learning pictures (files). Offline after the first visit via `sw.js` (#150, see “Offline”
  below: installs only the page, then fills every published recording and every picture of `pics/manifest.json`).
- **Offline** (#150, decided by Philipp, 6 Dec 2026; measured in #143 A3: on a slow connection one install event with
  all media ran into Chrome's ~5-minute limit and no service worker was registered; an update on a full device deleted
  the voices). `install` caches only `SHELL` (+ `pics/manifest.json`, so the page can count offline), then
  `skipWaiting()`. The media go into the `AUDIO` cache afterwards: the page (`offStart()`/`offFill()` in app_views.js),
  when controlled, sends `{fill: true}`; `fill()` in sw.js works for at most 60 s (`FILL_MS`, inside `waitUntil`), in
  batches of 8, pictures first, skips what is there, copies unchanged files (same `?v=`) from an older media cache and
  downloads only the rest; it reports `{fill: {done, total, pics, voices, ok, full, more, end}}` to every open page (at
  once, then about every second). The page asks again while something is missing and it is online: soon after a step
  that ran out of time, otherwise every 20 s, on `online`, on `controllerchange` and on each visit to the Helpers page.
  A network error stops a step (resumes later, nothing downloaded twice); `QuotaExceededError` stops it with `full`.
  `activate` deletes old app caches only; old media caches (`np-audio-*`) are deleted by `fill()` once the current
  `AUDIO` cache has every URL of both manifests – until then the fetch handler finds unchanged files there. The fetch
  handler is unchanged. The sign under the profiles in the main menu (`offH()`, `#offs`; hidden from `file://`):
  “⏳ 63 %” (not controlled yet = 0 %), “⏳ 63 % · 📶” offline, “✓ 📴” (aria-label “Ready offline”), “⚠ 63 %” storage
  full. The Helpers page, under “More ⋯” (#312): “Ready offline: page ✓ · pictures 433 / 433 · voices 3,782 / 3,782” (`offLine()`, `#offst`); a full storage says “⚠ Storage full: make space …” on its main part (`offWarn()`, `#offwarn`, also with “More” closed; `offShow()` updates both).
- **Items** (`ITEMS`): every word, phrase, sentence, syllable, letter, built sentence, booklet line has a stable `id`
  (e.g. `ani_dog`, `syl_ma`, `bk_b03_0`, `pat_this_ani_dog`). Kinds: `w` word, `p` phrase, `s` sentence, `syl` syllable,
  `abc` English letter, `sw` sight word, `lt` Dholuo letter (for review), `g` built sentence/name/question.
  **Never rename or reuse ids**: progress, recordings, corrections and helpers' exports are keyed by them
  (for unit ids and progress, see section 0: not binding while there are no learners).
- **Path** (`PATH`): generated at load time from `PATH_SPEC`, `LIT_SEQ`, `BOOKS`, `ABC_PAIRS`. Unit ids are stable
  (progress = `p.stars[unitId]`; see section 0 for the current phase). Unit kinds: `L` listen, `PW` pre-writing, `LT` letter, `LR` review, `BK` booklet,
  `CAP` capitals, `NUM` digits, `FL` fluency, `EL` English letters, `CVC`, `SW` sight words, `W` words, `P` phrases,
  `S` sentences, `PAT` pattern drill, `DO` doing-words, `D` dialogue, `ST` story, `T` typing.
  **Lesson size** (#34): `buildPath()` cuts a word, phrase or sentence range (`W`, `P`, `PL`, `S`) with more items than its
  stage's size (`LESSON_SIZE`: C 4, D and E 6, otherwise 8) into nearly equal lessons (`lessonParts()`: 10 with size 6 →
  5 + 5). `PATH_SPEC` keeps the old ranges. Unit ids: the start of each part (`C_W_ani_0`, `C_W_ani_4`; sentences
  `E_S_s1`, `E_S_s1_6`), titles count on (“Animals 2”, “Sentences 1 · 2”). A split lesson has `u.pool` = the whole old
  range: its choices come from there (`sessionFor()` → `options()`), the answer is always a word of the lesson.
- **Exercises** (`EX[type]`): meet, pick (modes like `n>p` = known language → picture), arr (tiles: letters, syllables,
  words), match, say (record and listen), type, q (story question), write (tracing board), lintro, eintro, ch
  (generic choice: first sound, capitals, names, counting), find, blend, kb (on-screen keyboard), tf (true/false
  with picture), book, part (reading-check part screen).
  Choices (pick, q, ch, tf) keep the space of the feedback line and ▶ under the answers from the start (`ansArea()`,
  hidden with `ghost` until the tap; also a 🔊 or word that appears only after the tap), so nothing moves and a quick
  second tap hits the same card (#31). The hidden ▶ holds what the button holds (`icon('next', '▶')`, #275), so both
  are equally high on every device.
  **That place lies inside a low window** (#211, decided by Philipp, 8 Dec 2026): after a wrong tap the screen goes on only
  with ▶, and on a window lower than about 660 px (a small phone, a browser tab) it was below the edge (four pictures,
  first sound, an English word with four pictures; only a swipe showed it). Below 700 px height (`@media (max-height:699px)`
  in app.css) the prompt card (big 🔊 96 px, big letter 80 px, prompt pictures), the paddings of the cards, the gaps and
  the feedback line get smaller; the pictures on the cards keep 64 px and every card stays at least 56 px high. Two
  pictures in one card (plurals 🐄🐄) stay on one line at every height (`:has(.emo+.emo)`, at most 64 px; at 360 px they
  took two lines and the card grew by 73 px). Where it still cannot fit (today: a word with its picture, phrases and
  sentences in both directions, `t>n` and `n>t`, stage C on, at 560 and 568 px, a few at 616), a wrong tap brings ▶
  into view (`goInView()`, app_session.js, also used by `introDone()` and, #212, the ways out of the introduction's board); a right tap never scrolls, and the next task
  opens at the top of the page again (`sesView()`). The one-line plural card needs `:has()` (Chrome 105+; older: two
  lines and the scroll). From 700 px on nothing changes.
  **The booklet page** (`EX.book`, #211, decided by the coordination, 8 Dec 2026): its ▶ (`.go.bk`) is `position: sticky`
  at the lower edge of the window while the lines scroll under it; at the end of the page it stands below the last line,
  so every line can be scrolled free. Where the page fits, it keeps its place under the lines. Sticky needs a body that
  is no scroll container: `overflow-x: hidden` on `body` made it one (so the older rule `.sx .go {position: sticky}` never
  had an effect); in lessons `body.full` has `overflow-x: clip` (cuts the same, Chrome 90+; on an older Chrome the booklet's ▶
  stays below the window as before). Only the booklet's ▶ is sticky: elsewhere it would cover a tracing board (#195).
  **The booklet in pages** (#230, decided by Philipp, 8 Dec 2026): on a small phone the sticky ▶ stood on the third or
  fourth line, and a child who did not scroll finished a booklet without seeing its last lines. Now `EX.book` draws the
  page, measures it and keeps only the whole lines that fit above ▶ (`ex.st`: `i` its first line, `k` its number of
  lines, `back` the first lines of the pages before; not a fixed number per window size). Where all lines fit under
  the title card nothing changes (one page, ▶ under the lines; 412×915: all 32). Otherwise the page gets `bkpg`: lines
  from the top, ▶ at the lower edge (`margin-top: auto`), the same box on every page. The title card is on the first
  page only; later pages start with a small “‹” (`small-link`, 48 × 44 px tap area) above their first line – below ▶
  it would be outside the window. ▶ shows the next page and on the last one finishes the booklet (`exDone(true, false)`);
  for 0.5 s after a page turned it ignores taps (`BOOK_WAIT`, a quick second tap as in #31). Not even one line under the
  title card (a very low window): every line on one page that scrolls, ▶ sticky as above. A resize (a turned device) and
  the end of font loading draw the page in view again from the same first line (`bookRedraw()`). A long line wraps
  inside its card (`.story .hand` wraps, the column is `minmax(0, 1fr)`): at 320 px the end of the sentence was outside
  the window in b11 and b26–b31.
  **The apostrophe of ng' as typed** (#226, decided by Philipp, 8 Dec 2026): some keyboards write ’ (U+2019), ‘, ʼ, `
  or ´ where a person types `'`, so a right answer in a typing task (`tech_password`, *wach maling'ling'*) shook and cost a
  star, the word search found nothing, and a helper's `dhiang’` was stored as a correction that `LG()` reads as dh · i · a
  · ng. `apos()` (app_core.js) turns exactly these five into `'` and nothing else. It is used on what is typed: the typing
  task (`norm()`, before the other characters are filtered; capitals, spaces, brackets and a leading “to ” as before),
  the word search (`dictList()`: the query, and for the comparison also the entries' English and Dholuo, so a stored
  text that holds ’ – a helper's own English word `I don’t know him`, an old correction `dhiang’` – is found with either
  apostrophe; nothing stored is rewritten) and a helper's Dholuo before it is compared or stored (`saveEdit()` `#eluo`,
  `saveAdd()` `#aluo`, the super-helper's “Correct is:” `revAnswer('fix')`). Not on notes, English, names, the admin's
  comment, nor on texts already stored (`np2`, backup files, `contributions/` load as they are). `LG()` is unchanged:
  ng' and ng stay two letters. The server does the same with the same five characters (`APOS`, #231). A device that
  already holds a correction with ’ (`dhiang’`) shows it in the word sheet as stored; “Save” there without a change now
  stores the text with `'` (for *cow*: the word itself, status `confirmed`), and that goes out with the next send – the
  device reads ng' again.
- **Handwriting.** `data_hand.js` strokes (coordinates: 0 top line, 50 middle, 100 base, 150 descender) feed both
  `tools/make_font.py` (font) and `writer()` in app_write.js (tracing). Levels: 0 demo, 1 guided (start dot, arrows,
  stroke order, direction check), 2 dots, 3 free on four lines (shape + position checked), `copy` (self-compare).
  Guided/dots (v5.9): one continuous movement may cover several strokes (“a” without lifting the finger) – a later
  stroke counts only if it was really drawn (path length); ink beyond the strokes (scribbling on) is rejected
  (precision ≥ 0.8). The direction of each stroke is judged on its own part of the ink (#84: from where the ink is at the
  stroke's start to where it is at its end), so “m”, “r”, “M” in one movement pass; a later stroke drawn backwards
  is not counted yet. After a wrong stroke the board replays it; a touch during any replay stops it and draws (#89).
  **Ends in millimetres** (#180, decided by Philipp, 7 Dec 2026): a stroke counts only if the ink comes near both of
  its end points. The tolerances are model units (17.25 guided, 15 dots, 18.75 free), but a finger is off in
  millimetres, and on a small board (a word, a 320 px screen) 15 units are under 2 mm: a correct stroke got no reaction
  at all. So the end rule allows at least 5 mm on the screen (`endTol()`: `max(tol, END_PX / sc)`, `END_PX` = 31.5 CSS
  px, Android has 160 px per inch; `sc` = px per model unit). Only the end rule (coverage, precision and direction keep
  their tolerances), while tracing only for the stroke that is due (a further stroke counted in the same movement keeps
  the old tolerance unless the ink runs along it, #194 below: otherwise the stem of a “t” drawn a little too long is also its crossbar), and at the free level
  through `allEnds()`. `tests/test_writing_mm.py` disturbs in millimetres at 360×740 and 320×568.
  **One movement: the 5 mm also where the ink runs along a further stroke** (#194, decided by Philipp, 7 Dec 2026): a
  further stroke of the same movement (“m”, “n”, “a” without lifting) gets `endTol()` for its ends when the ink runs
  along it (`along()`: every ink point marks the nearest point of the stroke if it is within `tol`; at least 60 % of the
  stroke's points are marked) – the long stem of a “t” only crosses the crossbar, which keeps `tol`. The direction of a
  stroke that counts only through these wider ends is looked for with them too (`et` in `wayOk()`; otherwise the
  movement drawn backwards from 4 mm beside its start counted). Tests at 360×740, 320×568 and 360×560.
  **One finger draws** (#181, decided by Philipp, 7 Dec 2026): the pointer that came down holds the pen (`pid`) until it
  lifts; `pointerdown`, `pointermove`, `pointerup` and `pointercancel` of any other pointer (a second finger, the palm)
  are ignored meanwhile. A pointer that has not moved 3 mm from where it came down may be a hand lying on the board: a
  new pointer takes the pen from it, and the one that moves 3 mm first keeps it. A new first touch (`isPrimary`, same
  `pointerType`) always gets the pen, so a pen-up that never arrived cannot leave the board dead.
  **Ink on the stroke just accepted belongs to it** (#181): a stroke counts at 80 %, so after a lift in the middle of it
  the rest was judged as the next stroke and got the ✗ (“a”, “g”, “q”; the rest of a stem as the dot of “i”). While
  tracing, and only where a ✗ would follow (`judge()` = the old check without side effects): the first pen-downs since
  the last accepted stroke that lie on it (precision ≥ 0.8 at `tol * 1.8`) join the accepted ink without a sound and are
  not judged again with the next stroke. Ink with the shape of the stroke that is due joins only if it goes on within
  5 mm of where the accepted ink stopped (the rest of the round part of an “a” runs up along its stem; the stem drawn
  upwards keeps its ✗). The next stroke is still needed, and ink on neither stroke still gets the ✗.
  **Taps get the replay, not ▶** (#181): while tracing and a line is due, a pen-down with less than 3 mm of ink (`TAP_PX`
  = 19 CSS px) is a tap. It does not count for `st.idle`; the third tap (`st.taps`) replays the stroke that is due (no ✗
  sound, no miss, the taps' ink goes), the second such replay (`st.reps`) also shows ▶. A longer pen-down sets the taps
  back, an accepted stroke taps and replays; a tap that stops a running replay is not counted. When a dot is due a tap is
  judged as before. `tests/test_writing_touch.py` covers all three.
  **A try that did not count fades** (#183, decided by Philipp, 7 Dec 2026): while tracing (not at the free level, not
  in “copy”), ink that changed nothing (no stroke counted, no ✗) used to stay in blue, was judged together with the next
  try and turned green with it: two or three lines side by side shown as a correct letter (measured: every glyph). Now
  it fades out in a second (`FADE_MS`; `st.fade` = when it began; no symbol, no sound: anything more needs a `design`
  issue) and is dropped when the next pen-down is lifted, so the new try is judged on its own. Exception, a broken
  stroke goes on (`goesOn()`): a pen-down within 8 mm on the screen (`CONT_PX` = 50 CSS px) of where the last one
  ended, and nearer to that end than to the start dot of the stroke that is due, keeps the old ink (shown fully again
  while the finger is down) and both pieces count together as before. The second condition is for round strokes (“o”,
  the round part of “a d g q”, “0”, “8”), where a new try starts where the failed one ended. Taps fade too; `st.idle`
  and `st.taps` count as before. No limit on the length of ink (decided in #183: it rejected 41–48 % of slow children
  with pauses). Known cost of the rule, measured over every stroke of every glyph at 360×740 and 320×568: an “e” lifted
  where its curve passes its own start dot (at about two thirds) and continued 2 mm or more further on is a new try,
  so the rest alone does not count and fades. `tests/test_writing_fade.py`.
  **The direction of a closed stroke; the 8** (#184, decided by Philipp, 7 Dec 2026, from #143 A5; `rightWay()`): a
  closed stroke (its ends less than 14 units apart: `o`, the round parts of `a b d g p q`, `0`, `O`, `Q`, the circle)
  must begin within `tol * 2.6` of its start and turn the same way as the model (the sign of the enclosed area). In an
  8 the two loops turn opposite ways and nearly cancel; the model's lower loop is a little bigger, so a child's 8 with
  the upper loop 20 % bigger got the ✗, and one with a lift in it nearly always. A closed stroke that crosses itself
  (`crossed()`: it encloses less than 25 % of the area of its box – the 8 has 6 %, all the others 78 %; decided from the
  stroke, not from the character) keeps the start rule, and its direction is read as for an open stroke: from the order
  of the ink along the model (where the first quarter of the ink lies on the model against the last quarter). Measured
  at 360×740 and 320×568, guided and dots: the upper loop up to 1.6 times and the lower loop up to 1.4 times as big, a
  lift anywhere, a shaky finger (1 mm) → accepted without ✗; backwards → ✗, now also with a bigger upper loop (the sign
  tipped there too, and it was accepted). Known, and left as it is: of the two 8s made of two rings that only touch,
  the one whose lower ring turns the wrong way is accepted now (was ✗) and the one whose upper ring turns the wrong way
  gets the ✗ (was accepted); an 8 begun at the crossing gets the ✗ at the guided level too (dots: as before).
  **A piece of an 8 is not the 8 yet** (found by the review of #184): the tolerance is wide against a small loop, so the
  first half of the stroke already covers 80 % of it (coverage, #81). Before, the sign happened to call such a piece
  wrong up to 60 % of the stroke, and it counted from 65 %; with the new direction rule alone the first 52 % (guided) or
  56 % (dots) counted as the finished 8, so a child who lifted just after the middle saw a green S. Now a stroke that
  crosses itself counts only when at least 62 % of its length was drawn (`knot()`, `KNOT_LEN`, in `judge()`): less is
  nothing yet, no ✗, and the rest may follow (both pieces then count together, #183). About the limit there was before,
  not a stricter one: the whole 8 drawn smaller is accepted down to 65 % of its size (dots: 70 %), as it was. Still
  known (strict `xfail`, #81): the first 62 % and more count as the 8, and the lower loop the wrong way round is not
  seen. `tests/test_writing_eight.py`.
  **The start dot above the finished ink** (#184): `paint()` drew the start dot, its number and the arrows of the stroke
  that is due first and the green ink of the finished strokes on top. Where a stroke starts on the stroke before, the
  child saw a green knob without a number and no arrow (26 stroke starts in 20 glyphs: `n m h r b p u`,
  `A B D E F G H M N P R T`, `5`). At the guided level they are now drawn above the green ink, still under a try that
  waits (blue), the live stroke and the replay; the orange band stays under the ink. **The dots level too** (#274,
  decided by Philipp, 9 Dec 2026, from the review of #184: #184 had left it as it was, so at the same 26 places its
  number was under the ink): its start dot and number are drawn above the green ink in the same order; the arrows and
  the orange band stay guided-only. Only the picture: what the board accepts is untouched. The finished
  letter has no start dot, the free level never had one. `tests/test_writing_startdot.py` reads the canvas.
  **Letter introduction on a low window** (#195, decided by Philipp, 7 Dec 2026; `lintro`, `eintro` in app_write.js): the
  introduction's board gets 30 % of the window height, so on a window lower than 700 px (a small phone, a browser tab, a
  device held sideways) the letter was 7 mm high, a stroke 3 mm beside the line did not count (coverage, which #180 does
  not touch) and ▶ was below the window. There the board stands on the left, as tall as the window allows
  (`innerHeight - 208`, at most 380 px), and the key word (picture above the word) and the syllable buttons (at least
  56 px) on the right (`.lside`, a grid; the right column at least 118 px); with “quick edit” the ✎ stands in that
  column. A digraph takes the arrangement that gives the bigger letter: beside the buttons on a wide window, on a narrow
  one the board above with 44 % of the height like the normal board – the page is then higher than the window, so the
  finished tracing brings ▶ into view (`introDone()`). A child who cannot finish gets it too (#212, approved by Philipp,
  8 Dec 2026): the board's ways out (three misses, three strokes without effect, the second replay after taps – on the
  introduction `showNext()` has no `.wnext` to show) bring ▶ into view with the same scrolling, without the pulse (it
  stays the sign of a finished tracing) and once per board (`st.out`: after it the upper part of the board is above the
  window, and a child who scrolls back to try again keeps the page). `eintro` gives its two boards 44 % instead of 30 %. Only the size
  of the board changes (`maxW`, `maxH` for `writer()`); `check()` and its tolerances in model units are the same. From
  700 px on digraphs and `eintro` keep the board above with 30 % of the height; the size is set when the screen is drawn
  (a rotation while it is open is not followed).
  **Single letters: no fixed 700 px** (#259, decided by Philipp, 9 Dec 2026, from #143 A5): with the board above from
  700 px on, a device just above was worse off than one just below (`a`: 13.6 mm high at 360×690, 9.3 mm at 360×710;
  a phone of 360×760 or 360×800 has such a window in the installed app). Lower than 700 px nothing changed. From 700 px
  on the board of the 21 single letters stands on the left **when that gives a letter at least 1 mm (6 CSS px of
  x-height, 50 units) higher** than the board above would: on the left `min((cw - 150) / lw, sideH / 182)` px per unit,
  above `min(min(cw - 36, 640) / lw, min(wh * .3, 380) / 182)` (`cw` the width of the exercise, `cw - 36` the card
  without its padding). Otherwise it stays above as before; the 1 mm keeps a window where both give nearly the same
  letter in the arrangement it had. So the letter never gets much smaller when the window gets higher, and the rule is
  the same on every device: 360×710 to 360×800 12.0–16.6 mm (was 9.3–10.5), 412×915 15.4–16.6 (12.0), a tablet upright
  600×960 16.6 (12.6), a tablet sideways 1024×768 16.6 (10.0). Above stay a big tablet upright (800×1232: 16.1 mm above,
  16.6 on the left) and a narrow, high window (320×900: `m` 11.8 mm above, 9.4 on the left). At a width of 360 px the
  letters go back above one after the other as the window gets higher, the wide ones first (`m`, `w` from about 845 px,
  `a` from about 970 px, all 21 at 1,200 px); at such a step a letter is under 1 mm smaller than just below it.
  `.lside` is not bound to a height, so the CSS is the same.
  **No whole name to trace in the capital-letter lessons** (#182, decided by Philipp, 7 Dec 2026, from #143 A5): each
  `CAP` lesson had one screen to trace an example name with dots (“Achieng'”). The board is scaled to the width of the
  name, so at 360 px a small letter was 4.6 mm high and the board forgave 1.4 mm: for the reviews' model of a careful
  finger 94 % of the names were not accepted at the first try. `capSession()` leaves the screen out, nothing takes its place (each capital guided and with dots,
  its small letter, “which name begins with …” and the two pairs written freely stay). It comes back when the board for
  words and names is bigger (after the trip; see also #81). `tests/test_capital_lessons.py`.
  **A word to trace has at most four characters** (#288, decided by Philipp, 10 Dec 2026, from #143 A5): a letter lesson
  (`letterSession()`) ends with its syllable and then one Dholuo word to trace with dots, a review lesson (`reviewLit()`)
  with one word to trace with dots and one to copy freely (`copy`, not judged). On the word board the letters of a
  five-character word are 5 to 9 mm high (a single letter: 11 to 14 mm): one stroke often counts for two, and the next,
  drawn correctly, gets the ✗ (the reviews' model of a careful finger at 320×568: 29 % of the five-character words not
  accepted at the first try, 3 % of the shorter ones). So the traced word has at most `TRACE_MAX` = 4 characters, counted
  with `luoOf(it).length` (the apostrophe of ng' counts): in a letter lesson the shortest word of its list, in a review
  lesson the first word of its drawn list (`fw`) that fits. The word to copy keeps five: the first word of `fw` with at
  most five characters that is not the traced word. Where no word fits there is no word screen, as before: today the
  letter lessons `f` (*ofuko*), `j` (*njugu*), `ng` (*rangi*) and `ng'` (*wang'*) keep their three letter screens and the
  syllable, and a review lesson is sometimes built without a word to trace (`B_rv_ng` in about half of its builds, the
  others in 0 to 5 %); in `B_rv_f` the traced word has no `f` (its three words with `f` have five characters; one of them
  is the word to copy). Only the length of the traced word changed: which words a lesson may use, how strokes are
  judged, the syllables, the other tasks and the order of the screens are the same, and so is the limit of five for the
  reading check's spelling words (`checkSession()`). Back to five when the word board is bigger (#81).
  `tests/test_trace_words.py`.
  ↺ starts the whole letter again; 👀 shows the whole letter on a clean board; after 3 misses
  ▶ appears, so nobody gets stuck – and, while tracing, also after 3 pen-downs after which nothing happened (no stroke
  counted, no ✗; `st.idle`, #180): an accepted stroke sets that count back to 0, a ✗ does not; no new symbol, no sound.
  The first guided “a” of a letter lesson has no automatic demo on purpose (the
  intro screen before it shows it). Known weaknesses of the check (free level accepts an “o” for “a” and other
  letters, colouring in counts) and the concept for a better one: issue #81;
  `tests/test_writing_check.py` documents them as strict `xfail` tests.
- **Voices.** Recording (IndexedDB on the device, or shipped in `audio/`) always wins; otherwise device TTS for English
  (`S.set.entts`) and the Swahili voice for Dholuo (`S.set.sw`). Shipped files carry a fingerprint (`ext:hash` in the
  manifest, `?v=hash` in the URL), so updates only download changed recordings.
  Two separate rates (#153): helpers' raw recordings are made at a fixed 128 kbit/s on the device (`REC_BPS` in
  `startRec()`, not each phone's default; a browser that refuses the option records without it), and the size children
  download is set when the build encodes from the raw files (`tools/merge_contributions.py`).
  **Microphone refused** (#175; a super-helper's device is shared with children): `micState()` (app_core.js) is `denied`
  when the Permissions API says so or the last `getUserMedia` (`micAsk()`) failed with `NotAllowedError` (in memory; the
  newest answer wins); then children get no 🎙️ and no toast on `say` (as without a microphone, no 🗣️ counted), and the
  recorder and the word sheet show a calm card with the way to allow it and “↻ Try again” (`micCard()`) instead of “● Record”.
  `NotFoundError` / `NotReadableError` get their own toast.
  **The apostrophe of ng' in English** (#300, decided by Philipp, 11 Dec 2026): Dholuo names and words in English lines
  keep their apostrophe (*Achieng'*, *Chieng'*), and the English device voice read it out (“Achieng apostrophe has …”).
  `cleanEn()` (app_core.js), the text both English callers hand to `tts()` (`sayEn()`, the English of `insPlay()`), leaves
  out an apostrophe (' or ’) that does not stand between two letters (end or start of a word, alone, quotation marks
  around a word) and one that follows ng, also between letters (*ng'a*, *Ng'wonna*); every other one stays, so *What's*,
  *don't*, *I'm* sound as before (*king's* becomes *kings*: the same sound). Only the string given to the voice: what is
  shown, stored, sent, searched or compared keeps its apostrophe (#226, #231), recordings play as before, and the Swahili
  voice for Dholuo (`tts(…, 'sw')`) gets the text unchanged (Swahili writes ng' itself; real-device list). An opening
  quotation mark ‘ goes the same way. The rule is a function inside `replace()`, on purpose not a look-behind (see
  section 7).
  English device voice counts only if `speechSynthesis.getVoices()` really has an `en*` voice (`hasEnVoice()`, `V.en`).
  Stage A (listening) never falls back to text: `listenSession` skips items without a voice (`canT`), the session is empty
  if fewer than 2 remain. The helper area shows the voice status and how many stage-A words have recordings (`voiceInfo()`, under “More ⋯”, #312).
  Plan: record all voices, English too, early; device voices are only a stop-gap. Tests fake an English voice (conftest).
- **Spoken instructions** (issue #135, decided by Philipp: build now, record in Boro). `data_ins.js` has one line per
  start screen and kind of exercise (`INS_LINES`: key|symbol|English|Dholuo) → items `ins_<key>` (kind `ins`, never
  renamed). The Dholuo field stays empty: the Dholuo super-helper writes it in the recorder (scope “Instructions”,
  ✎ = the normal correction, so the normal trust rules apply) and records it; nothing new in the contribution format.
  `insKey(ex)` (app_session.js) says which line goes with a task (pick by its resolved mode: hear → picture `tap_pic`,
  read → picture `read_pic`, picture → word `pic_word`, hear → word `tap_word`, word ↔ word `same`; `ch` by kind; write:
  trace or free). The first time a key appears in a session (`ses.ins`), `sesView()` plays it once in the child's home
  language before the task: learners of English (`dir 'en'`) only the **Dholuo recording** (never the device voice).
  **On the path English → Dholuo (`dir 'luo'`) nothing plays by itself** (#302, decided by Philipp, 11 Dec 2026: that path
  is for adults and older learners who read; “Look and listen.” did not fit them and often did not describe the task):
  they hear the English line (recording or device voice) only on a tap on the hint symbol, and a task's own sound starts
  at once. Nothing playable → silent, and the hint symbol stays a plain
  symbol; otherwise the hint symbol is a button that plays it (again) (`insSay()`). The reading check plays only on its part
  screens (the line of the part's tasks, then `check` “Tap as many as you can.” for timed parts), so no timed task is
  slowed down. Start screens: a 🔊 on the animal step and the name step plays the Dholuo recording, then the English
  (`insStart()`). Since #22 (decided by Philipp, 7 Dec 2026) the three profile steps also play their line **once by
  themselves** when they appear (`insAuto()`, flag `ctx.said`: once per step and visit of the profile screen, not on a
  re-render or after ‹): only the **Dholuo recording**, never the device voice (the child's language is not known yet);
  no recording → silent. The way-in step has no line of its own: it plays **only the line of the marked card** (#214,
  decided by Philipp, 8 Dec 2026, from #143 A1c; on arrival 🐣 `ins_way_new`; replaces “the three cards' lines in order”
  of #22: 🐣 stayed marked while all three lines played, so a non-reader could not tell which sentence belonged to which
  card; no Dholuo recording of the marked card → silent). ▶ on the name step plays nothing of its own and goes on, also
  with an empty name (#313). A tap on a way-in card plays its line (Dholuo recording, then English) and
  marks the card; the cards have no 🔊 of their own. `insPlay()` (app_core.js):
  while a line plays, the screen's own sounds wait (`insHeld()` in `sayEn`/`sayLuo`); any tap or key stops it (capture
  listener), `stopSound()` too. Since #135 a recording whose file arrives after a newer sound started (or the screen
  changed) is not played (`playAudio` compares `spk`). The helper area no longer counts them (#312: `insInfo()` removed; the recorder's “Instructions” and the plan show the same).
  **The result screen speaks** (#29, approved by Philipp, 7 Dec 2026, from #143 A1b): `VIEWS.res` plays one line once
  (`ses.res.said`, not on a re-render) with `insPlay()`/`insHome()`: `ins_try_again` (“Try once more – you are getting it!”)
  when the lesson is not passed yet (`again`), `ins_book_done` for the first passed booklet (#162), otherwise `ins_well_done`
  (“Well done!”); never two. On the path English → Dholuo (`dir 'luo'`) it speaks no line by itself (#302). The text on
  the screen is unchanged; the reading check result (`VIEWS.chkres`) stays silent (#110).
- **Storage.** `localStorage['np2']`: profiles, settings, local edits, added words, helper name/consent, device id,
  last send and last file (`S.lastSend`, `S.lastFile`, see below), super-helper key (`S.sup`), review answers (`S.rev`). IndexedDB `np_audio` / store `a`: recordings
  keyed `id|lang`. IndexedDB `np_guest` / store `a` (#314): the guest box, only on a device whose key covers Dholuo,
  opened (and so made) only there; `idb(name)` in app_core.js makes both (`DB`, `GDB`). Nothing leaves the device except an explicit send or export by a helper. No accounts, no analytics,
  no tracking – keep it that way.
  **Unsent recordings stay safe** (#100, app_send.js): when the helper area opens and after “✓ Keep”, `keepStorage()` asks
  `navigator.storage.persist()` if `persisted()` is false (no prompt; answer in memory only, `STORE`). Under the send
  button: “📤 N recordings not sent yet”, plus “⚠ Send soon …” when the storage is not kept or `estimate()` leaves
  < 50 MB (no line without `navigator.storage`). The recorder shows “📤 Send now (N)” next to “‹ Helpers” from 30
  unsent recordings, only online (`sendNowPill()`, count from `RECS`, a key → ts map of IndexedDB). Nothing is deleted or sent automatically.
  **A full phone** (#154): `keepStorage()` is also called when a profile is made (`mkP()`) and when a lesson ends
  (`finishSession()`), so a device only children use asks too; when `save()` cannot write `np2`, `SAVEFAIL` (memory only,
  cleared by the next good save) puts “⚠ This phone is full: … may not be saved. Make some space.” at the top of the
  Learners page, the Helpers page and the recorder (`FULLW` in `render()`, never on a child's screen, no sound), a
  helper's save (correction, written line, new word, note, review answer, “✓ Correct”) says “⚠ Not saved: this phone is
  full” instead of “Saved ✓” (`savedToast()`), and “✓ Keep” on a full storage says “Could not save: the phone is full.
  Make space, then tap ✓ Keep again.” (the clip stays; the line stays 7 s, `toast(m, ms)`). `DB.tx()` rejects with the
  failed request's error when the transaction has none yet, so a full device is recognised whether the browser reports
  it at the request or at the commit (which of the two a real full phone does is not tested: real-device list).
- **Skin tone.** `tone()` adds the darkest skin tone to every people/hand emoji (no switch since #66: our own icons will
  replace these emoji, #58/#59). Wrap new
  people/hand emoji in UI strings with `tone()`. Learning pictures are files, so the toned picture is a file too
  (e.g. `pics/noto/1f468_1f3ff_200d_1f37c.svg`, father), the same on every device.
- **Learning pictures as files** (#59, decided by Philipp, 5 Dec 2026: Noto, the style Android users know and the one
  the picture review #109 used). `pics/noto/` holds the Noto SVGs the app needs (`tools/vendor_pics.py` from a local Noto
  checkout, run by a person after new pictures), `pics/own/<item id>.svg` the illustrator's pictures (#65, #75: a new
  file replaces the Noto picture of that word, no code change). `build.py` injects two small maps, `PICS` (picture with
  tone, FE0F dropped → sha1[:8] of the file; the file name is its code points) and `OWN` (item id → sha1[:8]), and writes
  `pics/manifest.json` (every URL with `?v=`); the SVGs are never inlined. `emo(str, it)` in app_core.js turns a picture
  into HTML: `OWN` of the item (or of the noun of a built sentence) first, else each grapheme with a file becomes
  `<img class="emo" data-e="…" alt="English word">` (several for 👁️👁️ or 🐄🐄), anything else stays text (digits, ½,
  letters); a file that cannot load turns back into the emoji text (`emoErr`). Without `Intl.Segmenter` (very old
  browsers) the emoji text stays. Used wherever a learning picture is shown: `picH()`, memory, two players, meet cards,
  key words, booklets, dictionary, “Me”, profile animals (`avH()`), and the helper screens. **Not** the control icons
  (⚙ ▶ 🔊 …, #58) nor `tone()` in UI strings. `.emo` is sized like the emoji it replaces (1.15em, negative margins), so no
  line or card grows. The service worker fills the files into the `AUDIO` media cache (#150; unchanged files are copied
  from the old cache) and serves `/pics/` cache first; the deploy fingerprints `audio/` and `pics/` together.
  **Booklet pages get drawn pictures** (#276): one picture per page, `pics/own/<page id>.svg` (`bk_b06_0`), no code
  change (`OWN`, and `bookPicks()` gives the line its task). The illustrator works from `design/booklets/LIST.md`, written
  by hand with `python3 tools/booklet_pictures.py` after `build.py`: the facts (pages in `PATH` order, line with helpers'
  corrections, English, today's picture, picture task without an own picture, delivered) come from the built app in
  Playwright; only the briefs (must show / must not show / note) are hand-written in `design/booklets/briefs.tsv`, keyed by
  page id, with the line as it stands in `src/data_books.js`. `tests/test_booklet_pictures.py` fails when a booklet line in
  `src/data_books.js` no longer matches its brief, so a pull request that edits or moves a line updates the brief too
  (helpers' corrections never fail it; the list warns “check the brief”). One-word lines reuse the word picture (#75); the list says where that word picture is not drawn yet. The tests read what they expect from
  `briefs.tsv`, `pics/own/` and the app, so new briefs and delivered pictures need no change to them.
  `LIST.md` is a document for a person, committed, never touched by `build.py` or the workflows; whoever changes
  `briefs.tsv` runs the script in the same pull request. Cover pictures of booklets are not part of it.
- **Control icons** (#58; since 9 Dec 2026 all twelve wired names have a file: Tabler Icons, MIT, chosen by Philipp as an
  interim set until the designer draws our own; `design/icons/LICENSES.md`; `next` (▶) is Tabler's filled triangle, the
  only filled one, chosen by Philipp over an arrow and the triangle as a line, #275): `build.py` embeds
  every `design/icons/ui/<name>.svg` inline as `UI` (name → SVG, `tools/ui_icons.py`: only plain drawings – an allow list
  of the elements `svg g path circle ellipse rect line polyline polygon defs title`, and no event handler, link,
  `style`, `src` or `url(…)`: any other element would leave the inline SVG as HTML and could load something from
  outside; a file it skips is named on the console, and `tests/test_ui_icons.py` fails on it). `icon('name', '⚙️')` (app_core.js) shows the icon in a `<span class="ico" role="img" aria-label="⚙️">`,
  sized like the emoji (1.15em), coloured by the control (`currentColor`); without a file it returns the emoji, so an
  emoji without an icon stays and a new file needs no code change. Wired so far (names in `design/icons/ui-list.md`):
  header `settings`; bottom bar `path`, `games`, `words`; lesson `close` (✕), `next` (▶ of `nextBtn()` and the result
  screen, and since #285 the memory game won, the writing board's grey `.wnext`, “✓ ▶” and “❓ ▶” of dialogues and
  stories, the reading check's end), `again` (↻ result screen, memory game won, two players after a win), `close` also in
  the two-player middle bar, top left of dialogues and stories (`xBack()`), in the locked memory game and on the letters
  sheet of stage B (#285), `edit` (the ✎ of “✎ Jokony”), `listen` (🔊 in the exercises), `record`/`stop`
  (say exercise), `show` (👀 writing board), `path` (result-screen pill). Everything else still writes its emoji.
  Every name passed to `icon('…')` has its file and every file is called (`tests/test_control_icons.py`, #285: write
  the name out in the call).
  A further icon comes with the pull request that calls its name: every file is embedded, used or not (the twelve are
  about 4.5 KB). Tests and docs still name the controls by their emoji (▶, ✕, 🔊): it is the icon's `aria-label`; a test
  that reads a control's text uses `SIGN` (`tests/conftest.py`: the text with every icon replaced by its `aria-label`),
  so it passes with and without the file. Still the emoji (#285 left them, #58 decides): every ▶ that plays a recording
  (`play`, no file chosen: a triangle there would look like `next`), ↺ of the writing board, and the helpers' “↻ Try
  again” / “↻ Record again” / “↻ Again”.
- **Community data – send and review (v5).** App “Send” → `worker/somo-inbox.js` (checks size/consent, verifies the
  super-helper key, writes `role` into the file, strips any role/decisions sent by normal helpers) → one pull request
  per send into `contributions/inbox/` (title and commit “From the app: a helper” / “… a super-helper (luo)”, #170) → `inbox.yml` (validate, build, all tests, squash-merge, start deploy).
  `merge_contributions.py` applies **always review**: live are only (a) work of a super-helper for that language
  (Dholuo = text, new words, Dholuo audio; English = English audio), (b) suggestions a super-helper of that language
  approved or corrected (`decisions` in their files: `{c, a: ok|no|fix, v, at}`), (c) maintainer uploads outside
  `inbox/`/`unreviewed/`. Everything else goes to `review/queue.json` (+ polished audio in `review/audio/`), published
  with the site; the SW never caches `/review/`. Change ids `c` = sha1(kind|key|device|ts|value)[:12], so re-sends dedupe.
  Newest accepted version wins; pending suggestions older than or equal to the live one are dropped as superseded.
  Dholuo that arrives (`luo` of an edit or a new word, the `v` of a `fix`) has ’ ‘ ʼ ` ´ turned into `'` (`APOS`,
  `luo_txt()`, #231: an older app or a backup file may still hold them; the app does the same since #226, `apos()`), so `LG()`
  reads ng', and texts that differ only in the kind of apostrophe count as the same text. Notes, English, names and the
  admin's comment stay as typed; `c` is made from the text as sent. A test compares `APOS` with the app's `apos()`.
  **The app's stamps only count up** (#151, `stamp()` in app_core.js: `max(Date.now(), S.lastStamp + 1, S.lastSend + 1, S.lastFile + 1)`):
  `ts` of recordings, `at` of corrections, new words, notes and review answers, and the `now` of a send or file
  (→ `S.lastSend` / `S.lastFile`). So a wrong device clock (empty battery: 2010, or a year ahead) never hides unsent work or makes a
  new clip lose against an older one; after a send only the notes that were in it leave `S.notes` (`dropSent()`,
  by `at`).
  **A file is a backup, not a send** (#174, decided by Philipp, 7 Dec 2026; before, one mark `S.lastExport` let a saved
  file count as sent, and 111 recordings that existed only on the device showed “all sent ✓”). Two marks:
  `S.lastSend` moves only after the Worker confirmed every part (`doSend()`); only then are review answers marked sent
  (`S.rev.sent`) and notes handled (`keepSent()`, `dropSent()`). Everything “new” or “not sent yet” is measured against
  it: `sendAll()`, the count on the Helpers page, the outbox, `recsUnsent()`, the 📤 pill, the #100 lines, ✎ Jokony's count.
  `S.lastFile`: “💾 Save as a file” (`exportAll(false)`) holds everything newer than the last file, also what was sent
  already (review answers by their `at`), and moves only `S.lastFile` (“💾 File saved ✓”; nothing newer: “Nothing new
  since the last file”; the Helpers page shows “💾 Last file: …” under “More ⋯”, #312; the daily backup is “💾 Save a backup file” at the end of a recorder block and in the send sheets). “📦 Everything again” sets it too. Without the
  agreement a file opens the same “One question first” sheet as a send (`agreeSheet()`). Old `np2`: a missing `lastFile`
  starts with `lastExport` (no longer written); a missing `lastSend` is 0, so work that was only saved in a file is sent
  once more – harmless, the build takes each change id once. File and send formats are unchanged.
  `sendCount()` and ✎ Jokony's count use `RECS` when it is filled (kept current by `keepRec()`, `delAudio()`; set to `null`
  by `importAny()` and when another copy's state is adopted) and read IndexedDB only when it is `null` (1,738 recordings
  took 3 s at 4× CPU). Imported files keep their own stamps and lift `S.lastStamp`. Learners' dates (checks, ☀️, review) stay on `Date.now()`.
  Super-helpers' apps fetch the queue when online, show a dot on ⚙ and “🔔 N to check” in the helper area (#147), and send answers with the next “Send”
  (normal helpers' apps fetch it only for their notes, see below).
  **Contribution menu** (v5.6, `kmSheet()`): “✎ Jokony” top right of every exercise (behind the helper sum / PIN).
  It lists what is on the screen (tap → `openEdit(id,'km')`; save/cancel/back return to the menu), “💬 Something
  else” (`kmOther`, note with `lang: 'admin'`), a small “Quick edit” switch with a “?” bubble (`QUICK`: shows the ✎ in exercises,
  `openEdit(id,'lesson')` returns straight to the lesson; off when helper mode ends) and the number of things to send
  (→ outbox, back returns to the lesson). The helper area has “Feedback and ideas” (same note) and, under “More ⋯” (#312), the e-mail
  address from `config.json` (`feedbackMail`). Saving the word sheet with unchanged Dholuo but a note makes a
  **note** for the Dholuo super-helper (not a confirmation); unchanged without a note saves nothing. The Dholuo is compared
  after `apos()` (#226): the same word retyped with ’ is unchanged.
  **Notes** `{id, unit, ex, screen, ctx, lang: luo|en|admin, text, at, by}` (ctx e.g. “lesson “letter a” · screen 4 of 14 ·
  write “a” – guided tracing”) never change the app. `admin` notes become
  GitHub issues (`tools/make_issues.py`, run by `inbox.yml` after merging, label `feedback`, deduplicated by the
  note id). Other notes wait for the super-helper of their language: ✓ Done / ✗ Dismiss / **🚩 Not OK – to the admin**
  (decision `fwd`) → then in the admin's list: 🐙 Make an issue (decision `issue` + comment) / Done / Dismiss.
  **🚩 on every item** (#148): a language super-helper can pass any note, edit, new word or recording on to the admin
  (`revAnswer('fwd')` answers every suggestion of the item `fwd`; ↶ and the outbox as for other answers). The merge
  (`decide()`) takes the newest answer of a super-helper of that language; a `fwd` edit, word or recording never goes
  live and waits in the admin's list (`lang: 'admin'`, same `q`, `fwd` = the role that passed it on, e.g. “the Dholuo
  super-helper”, #149; a recording's language stays
  in `q`). There the admin sees it as the super-helper did, “Passed on as not OK.”, and can only ✗ Remove (`no` →
  rejected), Later, or **🐙 Make an issue** (#166, decided by Philipp, 7 Dec 2026: for a technical problem, e.g. the app
  recorded or saved something wrongly; a calm `btn alt` with the same optional comment field as for notes; answers every
  suggestion of the item `issue`): an admin's `issue` there counts like ✗ (`decide()`: removed, never live; the report
  says “the admin (→ GitHub issue)”); an admin's `ok`/`fix` there is ignored (always review). The issue is made by
  `tools/make_issues.py` (in `inbox.yml` after the admin's send is merged, like notes), one per entry, label
  **`passed-on`** (grey, not `feedback`: not a helper's note, so it has no “Your notes” state, #79), title “Passed on
  as not OK: ‹correction / new word / recording› ‹entry id› (‹language of a recording›)”, body: kind, entry id and its
  English word (`english()`: words, phrases, sentences and instructions, read from `src/`; other ids without), each
  suggestion's Dholuo text or “a recording (not attached; it stays in the public `contributions/…` file)” with
  “Helper N” and date, “Passed on by: the Dholuo super-helper”, the admin's date and comment; looked up first by its
  footer “Somo passed-on ‹id of the oldest suggestion›”, so it is never made twice. A newer answer of the language's
  super-helper still wins (then no issue). No 🚩 in the admin's own list. `read_all()` keeps every answer per suggestion (`decs[c].hist`) for this. In every review list a
  note is folded (“💬 A note from a helper – tap to read”, `ctx.open`); text, sender, date and context after a tap,
  the buttons from the start. Nothing in the review list plays by itself (▶ only).
  Roles in `SUPER_KEYS`: `luo`, `en`, `admin` (Philipp: `["en", "admin"]`).
  **No names in public** (#149, see section 9): `review/queue.json`, `review/community-report.md` (outside its
  “Erokamano” table) and feedback issues never say who wrote or decided something. `by` in the queue (field kept) is
  “Helper N” for a normal helper – one number per device (`helper()` in merge_contributions.py: the file's `device`, or
  the file itself without one, numbered by first appearance in `contributions/` in file-name order; files are only added,
  so numbers stay) –, “a super-helper” for a file with a `role` (e.g. her own flagged recording, #78), “Nawiri Pamoja” for
  a maintainer upload; `fwd` is “the Dholuo super-helper” / “the English super-helper” (`sh_role()`). The review screen
  shows these as they are (“Helper 2 · 18/12/2026”); an old queue with names still shows. Report: “Rejected” has
  Entry · Suggestion · Rejected by (“a super-helper”, or “the admin” for a removed passed-on item), “Feedback notes dealt
  with” Entry · Note · Result (done / dismissed / → GitHub issue / seen (own note)). Issues: “- From: Helper N” or
  “- From: a super-helper”, the admin's comment as “**Admin:** …”. The files in `contributions/` keep `by` and `role`.
  **Helpers see what became of their notes** (issue #79). After a send (not a file, #174) the app keeps a short copy of
  each note in `S.sentNotes` (last 50: `{at, text: first 80 characters, lang, id, c}`; `c` = the change id above,
  computed with `crypto.subtle`, `noteC()` in app_send.js). `review/queue.json` has `done: {c: "done" | "seen"}`,
  only ids and states, never texts or names: a super-helper's ✓ Done → `done`, ✗ Dismiss → `seen` (🚩 is not
  finished); notes that became GitHub issues: closed as completed → `done`, as not planned → `seen`. Closed issues
  come from `tools/make_issues.py --closed` (`gh issue list --state closed --label feedback`), which the deploy job
  writes to `.cache/closed-notes.json` before the build (missing file = none closed); the deploy also runs once a day
  (`schedule`), so a closed issue reaches the app within a day – simpler than `on: issues` with a label filter on
  both jobs, and ten closed issues make one deploy, not ten. A normal helper's device fetches the queue only in the
  helper area, only while one of its sent notes still waits (30 s limit as for super-helpers). The helper area shows
  “Your notes” under “More ⋯” (#312; ✓ Done, thanks! / 👀 Seen, thanks! / ⏳ waiting, newest first) and one
  toast for newly finished notes (“✓ Erokamano! 2 of your notes are done.”); on a visit with that toast “More ⋯” carries a dot (`NDOT`, `ctx.ndot`) until it is opened. A super-helper's own note in their
  own language, and a note in a maintainer upload, is `seen` right away (nobody else decides it; never ⏳ for ever).
  **Outbox** (v5.5): “📤 Review and send” first shows everything new (`VIEWS.outbox`), with ▶ and 🗑 per entry
  (↶ for review answers). **App open twice** (v5.8): a copy adopts what another copy saved (`storage` event) and
  re-reads the stored state when it becomes visible (`adoptStored` in app_nav.js) – otherwise the last copy to save
  overwrote the other's answers and notes.
  The key is stored per device (`S.sup`), not per learner profile: children may learn on a super-helper's shared device.
  So on such a device the helper area opens only with a 4-digit PIN (`VIEWS.pin`, chosen right after the key is
  verified; the key is not saved without it), 5 wrong tries → 1 minute wait (a lock that ends more than a minute from
  now came from a clock that jumped back and counts as none, `pinLocked()`, #152: offline the key link cannot help), helper mode closes after 10 minutes
  without a touch (`helperIdle`) and whenever the learner changes (`go('who')`, `pickP` → `lockHelper()`, on every
  device), and “Send” on a super-helper device asks for the PIN again right before sending (`sendPin`, issue #49:
  a child must not send live changes after the PIN was entered). Forgotten PIN: open the key link again. The PIN only keeps children out; the key
  itself is the real secret and is checked by the Worker.
  Recordings are trimmed and loudness-normalised with ffmpeg.
  **Automatic checks** (issue #78, numbers in `tools/check.json` = `CHECK` in `merge_contributions.py`, cached like `polish()`, nothing
  without ffmpeg): `quiet` (loudest moment of the original below −35 dB), `short` (< 0.25 s of voice after trimming),
  `long` (> 4 s for `syl`/`lt`/`abc`, 8 s for a word, 20 s otherwise), `clipped` (≥ 0.2 % full-scale samples), and
  `text` (a normal helper's edit or new word with a link or digits). Flags go into the queue as `opts[].warn` (per
  suggestion: one entry can have several recordings), the review screen shows one ⚠ line each (`REVWARN`), the report
  lists them per send. **A super-helper's flagged recording does not go live** but waits in the queue for a super-helper
  of that language (decided by Philipp, 5 Dec 2026: nothing broken reaches children during the recording week); her
  other recordings and maintainer uploads stay live. Flags are hints, never decisions.
  **Her own flagged clip in her list** (#176, decided by Philipp, 7 Dec 2026): an option is this device's own recording when
  the recording stored here for that entry and language has the same time stamp (`revOwn()`: `RECS.get(id|lang) === o.at`,
  `recScan()` when `RECS` is `null`; names do not help since #149). Display only: the row says “Your recording · ‹date›”,
  the question “Your own recording was marked. …”, and next to “✓ Good” is “↻ Record again” (`revRedo()` → `openEdit(id)`,
  `REDO`, cleared when the sheet closes). A new recording kept there (`keepRec()` → `revRedone()`) answers every option of
  the item `no`; it leaves the list, the new clip goes with the next send. “✗ Not good” / “✗ None of them” also removes the
  rejected clip from the device (`revDropOwn()` → `delAudio()`; only when the device's stamp equals an option's), so the
  plan counts the entry as open and ▶ Continue finds it. ↶ undo brings the item back; the device copy stays removed (the
  sent clip is still on the server). A newer take on the device (another stamp) is never removed. The queue keeps the role.
- **Recording week** (issue #136). *Plan:* Helpers → Record Dholuo opens on “📋 Plan” (Dholuo only; English keeps “In
  lesson order”). The blocks are one table, `RPLAN` in app_views.js (icon, name, `items()` in order): Sounds (`KIND.syl`),
  Instructions (the 5 start-screen lines first, shown only when `ins_*` items exist), Listening words (stage A; called “First words” until #179), Reading words
  (key word + the picture words of each stage-B letter lesson, as `letterSession()` picks them), Booklets (stage B), then
  **one block per stage** (#179, decided by Philipp, 7 Dec 2026: one block “Everything else” of 1,261 entries had no visible
  end): made from `PATH` (its stages in path order) and `ALL_STAGES` (sign and English name, e.g. “🔤 English letters”), not
  written by hand, so a new stage gets its block by itself; an entry goes to the stage of the first unit that uses it in
  `lessonOrder('luo', at)` (`at`: id → stage). What is left of stages A and B joins their own blocks instead of making a
  block of its own (`PLAN_INTO`: A → Listening words, B → Reading words; today one word, `num_zero` from the digits lesson). Entries
  in no unit would go to a last block “Everything else” (none today). `planBlocks()` computes `lessonOrder` once and
  passes it to `items(o)`. No two blocks share a name (🖼️ “First words” is stage C). An entry belongs to the first
  block that lists it; entries without Dholuo text are left out (except instructions: ✎ first). Reorder, add or split
  blocks in the table only. `planBlocks()` is memoised (key: number of
  items, edits, added words); `planDone()` counts recorded entries per block in one pass over `haveLocal` and `hosted.luo`
  (not `hasAudio()` per entry). ▶ Continue = the first unrecorded entry of the first unfinished block; inside a block the
  recorder works as before (`ctx.sc 'plan'`, `ctx.blk`; back → the plan); at its end “✓ Block done – Erokamano!” and the
  state (`planEnd()`, #174; N = `unsentSum()` since #177, the sum of `newCount()` and the Helpers page: texts, new words,
  notes, review answers and recordings newer than `S.lastSend` – recordings alone said “✓ Sent” after a text was corrected): N > 0 online “📤 N not sent yet” with 📤 Send now as the main button (the
  next block `alt`); N > 0 offline “📤 N not sent yet. They are safe on this phone – send when you have internet.” with
  “💾 Save a backup file” (`alt`); N = 0 “✓ Sent”. *Quick check:* after ■ Stop, `recCheck()` decodes the clip with an
  `OfflineAudioContext` at 48 kHz (one at a time, nothing kept) and `clipMeasure()` applies the server's measures: loudest
  sample, share of full-scale samples, seconds of voice after the same gain and a −40 dB trim (high-pass 70 Hz, rms over
  20 ms, 40 ms of voice to start; close to ffmpeg's `silenceremove`, not identical). `clipFlags()` = `audio_flags()`.
  A flag shows one line (`REVWARN` words: “⚠ Very quiet – record again?”), a big ↻ Again and a small “Keep anyway”; never
  red, never blocks. Cannot decode → no line. The server check stays the final word. *Listen back:* the new clip plays once
  by itself (`recPlayBack()`); a tap or key anywhere stops it (capture listener). Only one's own new clip: the review list
  never plays other helpers' clips by themselves (#148) – do not unify the two.
  *Entry view* (#177, decided by Philipp, 7 Dec 2026; 1,738 entries × three taps): **one main button in one place**
  under the card (`recMain()` → `.recmain`, `.recbig` 220 × 60 px): “● Record” → “■ Stop” → “✓ Keep”; after a hint
  “↻ Again”, with the ⚠ line, “▶ Listen” and the small “Keep anyway” in the row below (`.recsub`, nothing above the main
  button changes). Microphone refused (#175): `micCard()` stands in the main place. “✓ Keep” there ignores a tap in the
  first 0.5 s of the waiting clip (`keepRec(1)`, `rec.at`: a late second tap on “■ Stop”), and so does “↻ Again” there (`recAgain()`). “Skip ›” and the “📤 Send now” pill only while no clip
  is recording or waiting for this entry (the send sheet would drop the clip without a word). Leaving with a clip (`go()`: ‹ Plan, a chip, ⚙, the back key; ✎ on the card
  via `openEdit()`) drops it as before and says “Recording not kept” (only for `rec.fromQueue`). **“‹ Last one”**
  (small link, same rule as “Skip ›”): `ctx.last` = the entry kept last in this visit (set by `keepRec()`), `ctx.back`
  shows it with “● Record again”, “▶ Listen”, 🗑 and ✎; “Next ›” or a new take kept there goes back to `ctx.list[ctx.i]`.
  The link is also on “Block done” (the entry kept last was the block's last one), and “Next ›” leads back there.
  The word sheet keeps `recRow()` unchanged.
  **🗑 asks first** (#268, approved by Philipp, 9 Dec 2026, from #143 A2: one tap deleted a take not sent yet, without a
  word): the 🗑 of the entry view (`recMain()`) and of the word sheet's rows (`recRow()`) call `recDel()`, which asks the
  question of “Review and send” (`DEL_REC`, also used by `obDrop()`) and after a yes says “Recording removed from this
  device”. The question is at the buttons, not in `delAudio()`: `obDrop()` has asked already, and “✗ Not good” on an own
  flagged clip (`revDropOwn()`, #176) deletes without one. After the yes only the device's copy goes, as before.
  **“Recorded (N)”** (#193, approved by Philipp, 7 Dec 2026; the dictionary has no sounds or instructions, so after a send
  nothing let her record a sound again or correct an instruction's text): in the lists “Sounds” and “Instructions”
  a small switch under the line “Recorded here: …”, on its own line from the
  start (at 0 pale and not a button), so the main button of the entry view never moves when recordings come (#177).
  **In every list and each block of the plan** (#267, approved by Philipp, 9 Dec 2026, from #143 A2: built sentences and
  little words, 352 of the plan's 1,741 entries, are in no dictionary, so a slip noticed later could not be heard or
  recorded again, and a super-helper's take goes live without another review): the same switch in every list of the
  recorder (both languages) and, inside a block of the plan, on its own line under the block's name and bar (`ctx.rd`
  with `ctx.blk`; the list in the block's order, “‹ Plan” under it). The plan's counts, ▶ Continue, the end of a block and
  “‹ Last one” are unchanged; with the switch off the block works as before. In the list of what is recorded, an entry
  whose text has a space (phrases, sentences) or an instruction is one wide chip per line (`line`).
  N = entries of the list or block with a voice for this language (`hasAudio()`: on this device or published), the number
  “Recorded here” or the block's “N / M” shows too (`planDone()` counts the same); so a published take that is no longer on this device (🗑 after a send, another device,
  cleared browser data) can still be reached and recorded again; 🗑 shows only for a copy on this device. On (`ctx.rd`), `ctx.list` = those entries in list order and `ctx.i = -1` shows them as chips (instructions: the
  written line); a tap opens the entry view of #177 (“● Record again”, “▶ Listen”, 🗑, ✎ on the card) with “‹ All
  recorded” and “Next ›”. A new take kept there stays on the entry (`keepRec()` does not move on with `ctx.rd`); it replaces
  the old one as anywhere (newer stamp, not sent yet); ✎ is the normal correction. The plan's counts and ▶ Continue are unchanged. The send sheets “No internet” and “Not sent yet” offer “💾 Save a backup file”
  (was “… as a file instead”: a file is not a send, #174).

## 4. Decisions and why (please keep unless there is a good reason)
- **Dholuo literacy first, then English.** Dholuo is written almost as spoken; children learn decoding with words they
  know, then transfer. Letter order `a m o t i k u n l e p r b d g w y ch s ny dh th ng' ng j h f` was chosen so real
  picture words appear early. `f` comes last: not traditional Dholuo spelling, but it appears in real words (*ofuko*, *ofis*, *fuyo*), so children learn it (issue #37). Its key word `home_bag` (*ofuko*) is provisional until the Dholuo speaker confirms it.
- **Decodability is computed, not hand-curated.** Every task where the child has to read (in lessons, reviews and
  booklets) only uses words made of letters already taught. Words shown as feedback after an answer (e.g. the word under
  each picture after a first-sound task) may contain any letter: they are feedback, not a reading task (decided in PR #46).
  Helpers' corrections and new words automatically become reading material. This includes the true/false sentences in
  the reviews (`tfLuo(n, lower, known)`, issue #24). Syllable tiles (`sylTiles()`) only start with two consonants if
  they are mb, nd, nj or consonant + w/y. Other words (*mtoka*, *kudni*) get letter tiles instead.
  “Hear a syllable, tap it” in a letter lesson (`pick` `la>n`, `sylPicks()` in app_write.js, issue #160) offers only
  syllables made of the letters the child knows (`min(4, their number)`, never filled up from other syllables: the
  task's `only` flag in `pickSt()`); fewer than 2 such syllables → no such task (lesson m keeps its blend task, lesson o
  gets *ma* / *mo*). A letter with one syllable only (lesson o: *mo*) is not asked twice with the same cards: its second
  task asks the other known syllable (*ma*), so the child has to listen (#169, decided by Philipp, 7 Dec 2026).
  In a letter lesson a new picture word is **read first, then shown and heard** (`wordDrills()`, issue #161, decided by
  Philipp): `pick` `n>p` (the word alone, silent until the answer, 3 pictures), then `meet`, then `arr`, so the child
  decodes instead of remembering. A wrong answer on this first reading (task flag `first`) costs no star: `exDone()` does
  not count it in `ses.graded`; it is still re-asked later in the lesson (the re-ask counts) and noted in `ses.miss`.
  **The Dholuo to read is big** (#213, approved by Philipp, 8 Dec 2026, from #143 A1c; it was 26 px in `--clay`, the
  smallest thing on the screen): wherever a learner of English reads Dholuo and taps its picture (`EX.pick` with `st.a`
  `n` and `ex.la`: first readings, reading reviews, booklets, the review 🔁, the reading check) it is dark, in the
  handwriting style (`readH()`): a word as big as fits on one line (`readFit()`: `lg`, 46 px on a phone, else 34 px,
  else `md`), a line with spaces `md` and wrapping, as on a writing screen. Learners of Dholuo keep their prompt.
- **Every tap teaches** (#30, approved by Philipp in #38 and on PR #46): a child alone hears what it taps. Only with a Dholuo
  recording (`hasLuo()`, app_session.js: never the device voice for Dholuo; no recording → silent), never in the reading
  check (`ses.chk`), and after the spoken instruction (`insHeld()`); a newer sound or a tap stops an older one.
  First sound (`ch` `first`): after the letter's sound each picture's Dholuo word, in the order on the screen, 250 ms apart,
  the card being named marked (`.opt.sel`, the way-in mark; `X.chSay()`, once per screen; 🔊 repeats both); a tap on a
  picture answers at once and stops the names. After the answer a tap on a picture says its word, and where the word
  begins with the lesson's letter that letter lights up briefly (`chWord()`, `pulse` twice; the red mark of `hiFirst()`
  inside a wrong picture's word, the last a of *Kenya*, does not light up: it is no first sound); nothing is counted
  again. For 0.8 s after the answer the pictures ignore taps (`CH_WAIT`: a quick second tap, as in #31, would stop the
  answer's word and say the wrong picture's instead). Both found by the review of #30.
  **After a right answer the screen waits for the answer's sound** (#248, from Philipp's own test, specified by the
  coordination, 9 Dec 2026): it went on after a fixed time, so of a sentence of 2.5 s about 1.5 s was heard. Now
  `afterSound(snd, min, fn)` (app_session.js; `snd` = the promise of `sayLuo`/`sayEn`/`sayBoth`/`tapSound`, which ends
  with the sound, two sounds in a row are one promise) goes on 0.3 s after the sound ended (`ANS_SND.gap`), never earlier
  than the fixed time before (`min`: `pick` and `ch` 1.5 s, sentence tiles `arr` 1.4 s, `kb` and `tf` 1.3 s, “find the
  letter” 0.7 s, its letter starts 0.25 s after the tap), at the latest 8 s after the answer (`ANS_SND.max`: a broken file,
  a voice that never reports its end). A newer sound (a tap on 🔊, a picture after `CH_WAIT`: `spk` changed) ends the wait
  for the old one: then 0.3 s after that tap. Nothing played, and in the reading check (its pace must not depend on which
  recordings exist, #110): the fixed time as before. **The same when no sound has begun by the fixed time** (`sndAt` in
  app_core.js, set when a recording starts to play or the device voice is asked to speak): the long wait is for a sound
  the child hears, never for a file still loading (a published recording not yet in the offline cache, on a connection
  that hangs: every right answer sat 8 s in silence; found by the review of #248). Wrong answers, `X.q` (it plays nothing) and `match` are unchanged;
  the checks `ses === me && ses.i === at && view === 'ses'` stay in each place.
  A Dholuo letter tile or key says the letter's sound (`lsound()`), a syllable tile its syllable (`tapSound()`); the tap that
  completes the word says the word (right) or only beeps (wrong). English tiles, sentence tiles and the English letter
  lessons' “find the letter” (`lang: 'en'`) stay silent. “Find the letter”: after the beep the tapped letter's sound, right or wrong.
  The keyboard (`kb`) says the word once when it opens (`ses.fresh`, #208 below). True/false reads a Dholuo sentence after the answer too.
  Hear and tap the picture (`a>p`), learner of English, wrong: the Dholuo word, then the English (`sayBoth()`), as on `meet`.
  **A screen speaks by itself once, on arrival** (#208, from Philipp's own test, 8 Dec 2026): `sesView()` sets `ses.fresh`
  only on the first drawing of a task, and every exercise that speaks when drawn (`meet`, `pick`, `arr`, `say`, `type`,
  `write`, `lintro`, `eintro`, `ch`, `kb`) asks only that; drawing it again (a helper's “Save”, “✓ Keep”, a closed sheet,
  quick edit) is silent, 🔊 and the sounds after an answer are unchanged. The letter introduction speaks in one chain
  (`X.liSay()`): the instruction, the letter's sound, then the key word when the sound has ended (not earlier than 1.8 s
  after it began); its old timer for the key word made the letter's sound drop itself behind an instruction longer than 1.8 s.
- **Picture-based checks work without audio.** Children know the Dholuo names of pictures, so first-sound and
  read-and-choose-the-picture tasks work even before recordings exist.
- **Only clear pictures where a child reads or hears a first sound and taps a picture** (issue #25). `kidPic(it)` in
  app_write.js, used by `decWords(…, true)` (so also by the review 🔁 via `canDo(p).rd`, the `read` level of the games and
  the reading check), `firstSound()`, `reviewModes()` and `gameSetup()`. Out: decoration pictures (`~`), the topics in
  `KID_OFF` (`num` digits, `gram`, `time`, `math`, `tech`) and every picture shared by words with different Dholuo names
  (`sharedPics()`, computed from the data and helpers' corrections, words of `KID_OFF` do not count; today 🧍🏿 del/chung',
  😢 kuyo/pi wang', 🍽️ chiemo/san, 🧹 oywech/yweyo, 🧼 sabun/luoko, 📖 buk/somo). The data field `kid`
  (`📖|book|buk|kid`, set only on the Dholuo super-helper's word) brings a word back. The data field `nokid`
  (`🐃|buffalo|jowi|nokid`, issue #117) leaves out by hand a picture children name differently (🐃 “a cow”, 🐠 “fish”,
  🥤 “soda”, ❓, 👑, relations, 💡 🌬️ 🥶, verbs shown by a face or a tool); it is still met and heard in stage A and used in
  text tasks from stage C on. Order: `kid` > `nokid` > the computed rules. When a word gets its own picture (#75),
  remove `nokid` from its line. `firstSound()` also leaves out the topics `cvc` and `tr` (English reading copies:
  `cvc_pot` 🍲 is *agulu* like 🏺), as `decodable()` does for reading. A letter lesson with fewer than 3
  clear picture words keeps the drills of the few words it has (the other pictures to tap are clear ones too) and gets
  an extra “find the letter” task and syllables (today a, m, o, t, i, k, u, n, h, f and, since #117, j). Booklets are not filtered by `kidPic` for their own pages: their pictures belong to sentences, not to
  topic words. Own pictures for such words: #75.
- **The picture tasks before a booklet** (#245, with #242–#244 and #246, decided by Philipp, 9 Dec 2026): before a booklet
  each line was asked as “read the line, tap its picture” with the wrong pictures from the same booklet. A booklet's pages
  are about the same things, so a wrong picture usually also showed a word of the line (*kom ni e ot* with 🏠), and a line
  with a symbol (*baba ber* ❤️) was offered beside 👨🍼. Now (`bookPicks()` in app_write.js, computed, not hand-picked):
  a line is asked only if its picture is the picture of a word (`KIND.w`, also a decoration picture `~`: *kuon* 🍚) whose
  Dholuo stands in the line (whole words in a row, `bkWords()`/`bkHas()`; skin tone and FE0F ignored), or the page has its
  own picture `pics/own/<page id>.svg` (`OWN`). The other lines are only read in the booklet (today 103 of 134 lines keep
  a task; the list of the others goes to the illustrator, #75). The wrong pictures are clear pictures (`kidPic`, not `pl`,
  `cvc`, `tr`) of words that are neither the picture of a page of the booklet, nor a word whose Dholuo stands in one of its
  lines, nor a look-alike of such a word, nor any word of the same topic as such a word or a picture such a word shares
  (found by the review: *chiemo*, food, stands in b12's lines, and a banana beside the boy fitted the line in one draw of
  four; *winyo*, bird, and another bird in b11; 59 to 174 pictures are left for a booklet) (`only`: never filled up from the booklet or other
  sentences); `options()` keeps
  its rules (no two the same, no look-alikes), 3 pictures. A booklet whose lines all lose their task starts with the booklet
  (none today). b25 shows the buffalo as 🦬 on every page and its tile (🐃 is `nokid`, #117); its first two lines then
  have no task, since the word *jowi* has 🐃. Picture tasks outside the booklets are unchanged.
- **Look-alike pictures never in the same task** (issue #116). At card size 🧑🏿 head, 👨🏿 man, 👦🏿 boy, 🧔🏿 beard … are
  one head with shoulders. The groups are data: `PIC_LOOKALIKE` at the end of `data_words.js` (one line per group, item
  ids; a new word or a changed picture only needs an id there; the name `LOOKALIKE` is the look-alike *letters*).
  `lookAlike(x, y)` and `apart(its, n)` in app_core.js. Applied where a picture is shown: the choices of `options()`
  when the prompt or the choices are pictures (lessons, review, two players), `firstSound()`, and the memory board
  (`apart()`; `gameSetup().ok` counts only words apart, so one group alone keeps the tile 🔒). Only *which distractors*
  change, never which task (`canDo()`, `reviewModes()`, `gameSetup()` decide that). Too few choices left: more pictures
  come from the topic and the whole kind (`options(…, keep)`; stage-B reading tasks `pk(…, 1)` of a word take only clear
  pictures there, `kidPic`, and Dholuo text choices only from the readable pool); a choice task still left without another
  choice is dropped when the session starts (`startSession()` → `pickSt()`), never shown with a bad picture.
  Not grouped (checked): colours, sun/moon/star/rain, milk/water, walk/run, up/down. Baby/grandparents: field check (`docs/field/`).
- **Texts that differ only in case or end mark are the same choice** (issue #326). “Hello!” is *Amosi!* and the next
  phrase “I greet you.” is *Amosi.* (decided by Philipp with a Dholuo speaker, 23 Dec 2026; *Misawa* left the course).
  `options()` compares texts with `sameKey()` (app_session.js: case and the marks `. ! ?` at the end ignored), for the
  choices (no two that look the same) and for the prompt side (no other entry that looks like the asked one); the
  matching board (`X.mR`) accepts a card whose text looks the same, and the word-tile task (`EX.arr`) takes no extra tile
  from an entry whose prompt looks the same (*Amosi.* → “I greet you”: never the tile “Hello”). This also covers 18 other pairs today, mostly a
  sentence and a booklet line (*Mama tedo rech.* / *mama tedo rech.*) and “I can read.” / “I can read!”.
- **Numbers as dots before digits** (issue #26). Digits are taught in the NUM lessons of stage B (`B_num0` 0–4,
  `B_num1` 5–9). Until a child has reached the NUM lesson of a number's digits (`digitsKnown(s, p)`: `frontier(p)` past
  that lesson; learners of Dholuo always know them), `picH()` shows the number words 1–10 as orange dots in rows of five
  (`qtyOf()`, `qtyH()` in app_session.js), not the digit: the stage-A lessons “Kwan”, the review 🔁 and two players.
  A task with a dots card offers only dots cards beside it (`options()`), never 12 or 500. Unchanged: the memory game
  (picture ↔ the same picture), the word after an answer (feedback), the path tiles and the dictionary.
  **Digits as a picture fit their card** (#228): from 100 on a number word's picture is its digits (class `txt`). On a
  choice card `picH()` sets `--n`, the number of characters, and app.css sizes the text from it (`.opts.pics .pic.txt`);
  the two columns of picture cards never widen (`minmax(0,1fr)`). Before, 200, 500 and 1000 pushed their card out of a
  360 px window and the page moved sideways with a tap.
- **Lesson size grows along the course** (issue #34, decided by Philipp, 6 Dec 2026). About 4 screens per item
  (`wordsSession()`: 8 items = 31 screens), so C has 4 items per lesson (≈ 19 screens; where *Anyalo somo* children start),
  D and E 6 (≈ 25), F, G and H 8 (≈ 31, older children). The split is computed in `buildPath()`, not written by hand into
  `PATH_SPEC`. No hard cap on screens: it would cut spelling and speaking. Small lessons would let a child solve by
  elimination (the same 4 words in every choice), so a split lesson takes its choices from the whole old range.
  Dialogues, stories, `PAT`, `DO` stay whole (`E_DO` is still about 31 screens). The rewards were not re-tuned for the
  longer path (335 lessons, was 256): `SEEDS` waits for the final structure (after #134, #39); until then the plant reaches
  its last stage before the end of the path (strict `xfail` in `tests/test_seeds.py`).
- **Mastery.** In stages B/B2 a lesson counts with 2 of 3 stars (stars: ≥90 % right = 3, ≥70 % = 2, else 1); after 3 tries
  it opens anyway – nobody gets stuck. “Tem kendo! 💪🏿” instead of failure.
- **One profile = one learning path** (issue #21, decided in #19). Direction (`p.dir`) and start stage (`p.start`) are
  set only in `mkP()` when the profile is made and never change. Making a profile has three steps (`VIEWS.newp`, #132):
  the animal, the name, then the three ways in. **The name is optional** (#313, decided by Philipp, 12 Dec 2026, from the
  foundation comparison in #143: “we do not put the name in a child's way either; it can be changed later”; replaces the
  required name of #132, whose bubble stopped a child alone who cannot write yet): ▶ and Enter go on also with an empty
  or blank field (no bubble, no sound), the profile gets `name: ''`; the field is not focused by itself (on a device the
  keyboard could cover ▶), placeholder “Nyingi / name (not needed)”, the spoken line `ins_name` “Write your name if you
  like. Or tap the arrow.” **The three way-in cards take no tap in the first 0.8 s after the step appears** (`WAY_WAIT`,
  `wayAt` set in `nameNext()`; found by the reviewer of #313, measured by the review supervisor in 30 of 30 cases at six
  sizes): ▶ of the name step lies where the second card is, so a quick second tap marked 📖 *Anyalo somo* and the next
  ▶ made a profile at stage C, which cannot be changed afterwards. ▶ itself is never delayed; a clock that was set back
  lets the tap through (as `navTap()`). Adults still tell profiles apart, because every animal exists only once on a device (#35). A
  profile without a name shows only its animal (first screen, the way-in step, “Me”, the ⋯ sheet, the delete question;
  “–” on the Learners page). The ways in are `WAY_CARDS`. **Way in: tap marks, ▶ chooses** (#22, decided by Philipp, 7 Dec 2026, from
  #143 A1b: a non-reader tapping 📖 landed in stage C at once): a tap on a card speaks it and marks it (orange border,
  only the last tapped card); 🐣 *Achako* is marked from the start; the big orange ▶ below the cards makes the profile with
  the marked way (`wayGo()` → `mkP()`). The steps speak by themselves (section 3, “Spoken instructions”); the way-in
  step only the marked card's line (#214: what the child hears belongs to the card that is marked). ✎ Rename
  (`pNameSave()`) saves an empty field as no name (#313). There is no direction switch anywhere (not on “Me”,
  not in the helper area or settings). A wrong pick → delete the profile in the adults' area (⚙ → Learners → ⋯ → Delete, `delP()`) and make a new one.
  The path shows only this child's stages (`stagesFor(p)`, also the stage badges on “Me”; #133/#27): learners of Dholuo
  start at C without A, B, B2; *Anyalo somo* (`dir 'en'`, `start 'C'`) has no A and B, and B2 is an optional stage before C
  (tile “optional”, `stageOpt()`, open, never required: the frontier and ▶ start at C). A stage tile is open when the first
  lesson of the stage is open (`stageOpen()` → `unlocked()`; H also with “Our own words”); a closed tile is dimmed, keeps its
  symbol, shows a small 🔒 in the lower right corner and cannot be tapped.
  **Stage B shows its progress without digits** (#201, decided by Philipp in #134; the tile's “12/81” cannot be read by a
  child who reads no digits yet): between the heading and the path a row of the 27 letters of `LIT_SEQ` in the handwriting
  font (`litRow()`, only on stage B); a letter whose letter lesson is passed looks like a finished node, the others pale
  like a locked one. Nothing is stored; it is a picture, not a reading task (the pale letters are not asked).
  **One tap opens the letters big** (#218, decided by Philipp, 8 Dec 2026, after the review of #201: a cell of 24 × 34 px
  with 3 px to its neighbour was too small for a child's finger): the cells of the small row are `<span>`s and say
  nothing. With no letter learnt the row is a picture (`role="img"`, no edge, does nothing); from the first learnt letter
  the whole row is **one** button with a press edge (`press-line`, `aria-label="Letters learnt"`). It opens a sheet
  (`litSheet()` → `sheet()`): the same 27 letters at least 56 × 56 px, `space-sm` apart (the rows 12 px: 8 + the press
  edge), learnt ones as buttons with a press edge, the others pale `<span>`s (not focusable). A tap on a learnt letter
  says its sound (`litSay()` → `lsound()`, nothing playable → silent) and never opens a lesson. The sheet closes with ✕,
  a tap on the dimmed page (only this sheet; the others close with their buttons) and the back key first
  (`backTarget()`); on a small window it scrolls inside and ✕ stays at its lower edge (`.lsh .sendb`, sticky: at
  320×568 the 27 letters are higher than the window, and ✕ was cut in half or out of sight).
  **How the path opens** (#218): the home screen scrolled the next lesson to the middle after 50 ms, so from the fourth
  lesson of stage B on the row was above the window and the child never saw a coloured letter. Now, when the row is
  shown, no stage tile was tapped (`!ctx.stage`) and the next node does not fit in the window together with it (its
  bottom below `innerHeight` minus the bottom bar with the page at the top), the page stays at the top for 1.5 s
  (`homeScroll()`), then scrolls the node to the middle (`smooth`; with `prefers-reduced-motion` at once). A swipe
  (`pointercancel`: the browser took the touch for scrolling), a `wheel`, a `pointerdown` on something that can be tapped
  (`HOME_TAPS`: a lesson, also a locked one, a stage tile, the row, a tab of the bottom bar, the logo, ⚙, 🌱 and ☀️) during the pause, or a page that is no
  longer at the top, cancels it: the child is already doing something. **A tap on nothing** (the heading, empty space, also the empty part of the header and of the bottom bar)
  does not (#283, approved by Philipp, 10 Dec 2026, from #143 A1c; replaces “a touch cancels it” of #218): it is not yet
  the child doing something, and a child who cannot read and does not swipe was left with only finished lessons in view.
  **After the letters sheet** (#283): every tap on the row is such a touch, so the pause never ended with the next lesson;
  now when the sheet closes (✕, a tap on the dimmed page, the back key: `closeModal()` → `litShut()`) and the next node is
  not completely inside the window (under the header, above the bottom bar, `homeSeen()`), it is scrolled to the middle
  as at the end of the pause (`homeGo()`), a moment later (`setTimeout`: after the back key the browser puts back the
  history entry's scroll position, which stopped a scroll begun at once). Not when a stage tile was tapped or after #247
  (`ctx.stage`). Otherwise, on every other stage and after a tap on a stage tile nothing changed.
  **A quick second tap on ✕** (#303, approved by Philipp, 11 Dec 2026, from #143 A1c): ✕ lies over the bottom bar (at
  every measured size from 320×568 to 800×1280 it reaches over all four tabs, its middle is at the left edge of
  “Weche / Words”), and the first tap closes the sheet at
  once, so a second tap 100 to 700 ms later opened the word list instead of leaving the child at its next lesson. For
  0.8 s after the sheet closed (`LIT_WAIT`, the time of `CH_WAIT`, #31; set in `closeModal()` for `lsh`, also after a tap
  outside and the back key) the tabs of the bottom bar take no tap (`navTap()`); one tap on ✕, a tap outside and the
  back key close the sheet as before. Without the sheet, after any other sheet and from 0.8 s on, a tab opens at once.
  A device clock that is set back after the sheet closed does not leave the bar dead (`litAt` lives as long as the page: a
  negative difference lets the tap through; from the review of #303, where one hour back silenced all four tabs).
  Only the bar: the path under the dimmed page and under the 🌱/☀️ bubble (`tip()`, closes on its own tap at once) is not
  guarded (see #303: a quick double tap there can open the lesson below; not the same guard), and neither is what lies
  under the ⚙ menu, which also closes at once on a tap on the dimmed page (the reviewer: two taps over “Words” open the
  word list).
  The pause runs once per opening of the path (`ctx.hs`): the screen is drawn again 0.8 s after the app starts (it opens
  the path of an only profile by itself) and when another copy of the app saved, and such a redraw neither puts the page
  back to the top nor starts a new pause; the node is looked up when the pause ends.
  **Back from a lesson to its own stage** (#247, specified by the coordination, 9 Dec 2026, from Philipp's own test): the
  path opened at the frontier after every lesson, so a child repeating an earlier lesson, or a helper with “All lessons
  open”, landed in another stage. Now a lesson opened from the path (`startSession(u, q, path)`: a node, ▶ and ↻ of the
  result screen, a dialogue or story opened from the path) remembers when it starts whether it is the child's next lesson
  (`ses.back = pathAt(u)`: `null` for the frontier, else `{stage, at}`). ✕ (`quitSession()`), the back key in the lesson
  and on the result screen, the result screen's path pill and its ▶ where there is no next lesson to open (`toPath()`),
  and the ✕ of a dialogue or story from the path (`dlgBack()`) open the path with `{stage, at}`: that stage, and the
  lesson's node (`#atnode`) scrolled to the middle at once, once per opening (`ctx.atd`; no #218 pause). The next lesson
  comes back without a stage as before: after finishing, the path shows the new next lesson, also in a new stage (decided
  by the coordination: the child sees what it has just opened). The same holds when the lesson was not the frontier at
  its start but its finish moves the next lesson into another stage than its own (`finishSession()` compares the
  frontier's stage before and after and sets `ses.back = null`, `ses.opened`; found by the review: from stage C on the
  lesson after the frontier is open too, so the last lesson of a stage can be finished first), and for ↻ on that result
  screen (`startSession()` hands `opened` on while the view is the result screen: ✕ in the repeated lesson, or its
  result, still show the new stage). Opened from the path again later, that lesson comes back to its own stage. Unchanged: the review 🔁, the reading check, dialogues and
  stories from “Play”'s lists, ▶ on the result screen opening the next lesson, the stage tiles and the bottom bar's path tab.
- **Profile animals** (issue #35). 24 emoji animals (`AVS`, all familiar in Boro); a new child picks one no one has.
  When all 24 are taken, the “+” screen shows every animal again with a coloured ring (`freeAvs()`): the profile gets
  `p.ring` (1, 2, …; colours `RINGS` from `design/tokens.json`, repeating after 4), drawn by `avH(p)` wherever the animal
  is shown (main menu, header, “Me”, Learners). Profiles without `p.ring` look as before. The “+” screen is never empty.
- **Header and adults' area** (issue #51, decided in #19). Left: the logo is a button to the main menu (`go('who')`,
  which also ends helper mode); inside a profile the child's animal sits next to it and “Nawiri Pamoja” is hidden.
  Right, inside a profile only: 🌱 and ☀️ (today's goal; tap = bubble). No 🔥 streak (removed in #63). Right, always (not in lessons or two-player,
  which are full screen): ⚙ → `adultOpen()` → the ⚙ side menu; for a super-helper with something to check, a small `--clay` dot on ⚙ (no number, #147). “Inside a profile”
  = a profile is chosen and the screen is not in `NOKID` (main menu, new profile, the adults' screens). Must fit 320 px.
  **The ⚙ menu** (issue #66, gates decided by Philipp there; a side menu since #72, no menu page) slides out from the
  right under the header (`#amenu`, `adultMenuDraw()`; rest dimmed, ≤ 0.22 s, no motion with `prefers-reduced-motion`).
  ⚙ again, a tap outside or back (first, before anything else: `backTarget()`) closes it; `go()` closes it too. It marks
  the page open (`adultArea()`) and shows the same dot (no number) on Helpers. Choosing another page (`adultPick()`) ends helper mode
  and `learnOK` first, as the old menu page did. Three pages:
  ✎ **Helpers** (`VIEWS.helper`, `helperGate()`: sum or PIN, turns helper mode on; **the daily work first, everything
  rare under “More ⋯”**, #312, decided by Philipp, 12 Dec 2026: long texts, numbers and rare buttons put off helpers who
  are unsure and new to phones; it was 2,525 px high at 360×740, now about 1,350 with “More” closed). Main part, in
  this order: “✎ Helpers”, “Try anything you like. Nothing leaves this device until you tap Send.”, the storage warning
  (`#offwarn`, only when full; after it once “⚠ A guest's recording was not saved …”, #314), “🔔 N to check” (super-helper), the five work buttons, “🎙️ Let a guest record” with its line and, when the guest box is not empty, “N from guests: listen” (#314), “Your name and agreement” (word for
  word as before; #315), “Send to Nawiri Pamoja” (📤 with `#sendn`, `#keepw` and its paragraph; without `sendUrl` the
  file buttons stand here), “Feedback and ideas”, 📖 the guide, “More ⋯” / “Less”, and “Leave helper mode” always last.
  Under “More ⋯” (`helperMoreH()`, drawn only when open): “Your notes” and the e-mail line, “Files” (save, import, last
  file, everything again; `helperFiles()`), “Super-helpers” (key field or ⭐ line), “⚙️ Settings” (three switches, voice
  lines and tests, install: the button after `beforeinstallprompt`, or on an iPhone or iPad the button below), “About this app's Dholuo and voices” (`voiceInfo()`, the numbers paragraph, `#offst`),
  “Erokamano!”. Open = `ctx.more` of the view: a `render()` (every switch) keeps it, a fresh `go('helper')` (a new visit,
  ‹ Helpers, the back key) starts closed, `go('helper', {more: 1})` opens it at once (only tests use it; nothing in the
  app leads straight to the key field or the settings: a key link and a key saved offline go through `setKey()` and the
  PIN screen by themselves). No `<details>`.
  **iPhone and iPad** (#327; the button decided by Philipp, 23 Dec 2026): Apple gives a website no way to start the
  installation (Safari never fires `beforeinstallprompt`), so “📲 Install on this device” never came there. In its place
  stands “📲 Install on this iPhone” / “… iPad” (`iosBtnH()`, next to `installApp()` in app_views.js), and, since it is best
  done before the work starts, also on the main part under the guest door with one line why. A tap (`iosInstall()`) opens a
  sheet with the steps by hand; they name both places of “Share”: behind ••• (iOS 26) or three lines (iOS 27) beside the
  address, or on the screen (older, or another tab layout). **Somo from the Home Screen has a storage of its own** (WebKit
  bug 181849: by design) and starts empty: unsent work, guest recordings, name, key and PIN stay behind in the browser. So
  the sheet counts at the tap (`unsentNum()`, `guestScan()`) and shows the steps only when nothing waits; before that it
  asks to listen to the guests' recordings, then to send. Only when `iosOn()`: `isIOS()` (user agent iPhone/iPad/iPod, or
  `MacIntel` with touch points: an iPad that says it is a Mac) and not `homeScreen()` (`navigator.standalone` or
  `display-mode: standalone`). Android, desktop and children's screens are unchanged. `build.py` adds
  `apple-mobile-web-app-capable`, the older way to say what the manifest's `display` says. Not yet seen on a real iPhone. What every visit does is unchanged (`offFill()`, `keepStorage()`,
  `sendCount()`, `refreshQueue()`, `notesNews()`, the last one now before the page is drawn),
  👥 **Learners** (`VIEWS.learners`, `learnersGate()`: always the sum, never the PIN, sets `learnOK`, not helper mode;
  the profiles first – per child ☀️ today, 🔁 due, the numbers (🌱 · lessons · words), below them on their own line the way in
  with the icon and name of the profile screen (`wayIn()`, #131: 🐣 Achako / 📖 Anyalo somo / 🔁 I speak English; only icon and
  name fit one line at 320 px, the legend below explains them), big 📏 Reading check, small ⋯ → `pMenu()`: rename, change animal,
  delete – then one short paragraph per sign) and 🌈 **What things mean** (`VIEWS.legend`, no gate, 🌈 chosen by Philipp in #72; one paragraph per
  symbol, the place for future explanations; Dholuo later with #50). The skin-tone switch is gone.
  There are no “‹ ⚙️” links. The back key on a page or its gate, the gate's Back, the PIN's ‹ Back (`pinCancel()`) and
  “Leave helper mode” return to where ⚙ was first tapped (`adultFrom`, `adultLeave()` → `adultBack()`) and end helper
  mode and `learnOK` (Philipp's decision in #55); back inside the Helpers page (from recording, checking, the dictionary … to the overview) keeps helper mode on. “Me” shows only the child's own things. 🔁 stays a button on the path. No dead ends: `list`
  and `memory` keep the bottom bar (Play active), dialogues and stories have a ✕ top left, the dictionary opened from
  the helper area has “‹ Helpers” (`tests/test_header_adults.py` checks every screen).
- **The guest door** (#314, decided by Philipp, 12 Dec 2026, from the foundation comparison in #143: the helper area needs
  reading, English and a sum, so people without any experience with phones could not contribute; a slim version before
  Boro, an exception to the freeze). On the Helpers page under the five work buttons “🎙️ Let a guest record” (`guestDoorH()`)
  opens a sheet for the owner, “Who is recording?” (`guestSheet()`, the name trimmed and cut to 40 like a helper's);
  “▶ Open the door” asks for the microphone first (`micAsk()`: the system's question lands with the owner; refused → the
  door stays shut and the page shows `micCard('guestTry()')`, scrolled into view: on a small phone the card lies below
  the window and the owner would see nothing happen), then ends helper mode (`lockHelper()`) and opens
  `VIEWS.guest` (full screen like a lesson; not in `AREA`; ✕ and the back key → `adultLeave()`, to where ⚙ was first
  tapped, never to the Helpers page). The guest's screen has no English and no running text in any state: the name with
  `edit` (a tap: the name sheet for the next guest, “OK”/“Cancel”, the only English behind the door; hidden while a clip
  records or waits, since a sheet drops the clip), the picture (`picH(it, 'xl')`, its `alt` emptied) and the Dholuo word
  in the school script (`readH()`), one big button in the middle and small ones beside it (icons `record`, `stop`,
  `listen`, `again`, `next`, `close`, `edit` only; no ✓ at the door): `record` → `stop` → the clip plays once by itself
  (#136), then big `next` (= keep and go on, `guestKeep()`), small `again` and `listen`; with a flag of the quick check no
  text, but `again` big and `next` small and white like `again` (orange means “keep” only for a clip without a flag); with
  `quiet` (almost no voice) the same small white `next` keeps nothing: it drops the clip and goes on (`guestDrop()`, as
  `guestSkip()` before a recording), and `guestKeep()` refuses such a clip, so a clip without a voice is never kept and a
  guest who does not know the word is not stuck on it (#319 and the review of PR #329; `short`, `long` and `clipped` are kept). `stop` takes no tap in the first 0.7 s after the
  start (`guestRec()`, `guestStop()`, `GUEST_HOLD`, #319): a guest who has never used a phone often taps twice, and the
  second tap landed on `stop`; the recorder and the word sheet keep `startRec()`/`stopRec()` without a wait. Before a recording the small `next` beside `record` (go on without one,
  `guestSkip()`) is white like `again` (`.gskip`): orange means “keep” and appears only with a recording. `again` and `next` take no tap in the first 0.5 s after the stop (`GUEST_WAIT`,
  #177). After a kept clip ⭐ *Erokamano!* fills the card for 0.8 s; the end of the list and a clip that could not be saved
  show it with a big ✕ (a full device also leaves `S.guestLost`, shown once on the next visit of the Helpers page:
  “⚠ A guest's recording was not saved …”). Entries (`guestList()`, `guestOk()`): words with a picture (`picOk`, not the
  copies `cvc`/`tr`, **and not the 34 entries whose “picture” is text**, `GUEST_TXT`: the numbers 1–500, = and ½, because
  the guest needs no reading) with Dholuo text, first stage A in course order (`stageAWords()`, the list `voiceInfo()` counts),
  then the other words in `lessonOrder('luo')`; never “not sure”, never one with a Dholuo recording (`hasAudio`) or in the
  box; walked once, so a passed entry does not come back while the door is open. `ins_guest` (“Look at the picture. Say
  its word. Then listen.”, 🎤) plays once when the door opens, only as a Dholuo recording (as `insAuto()`); its `listen`
  only when that exists. **`by` is the guest's name, empty = the fixed word `Guests`** (`guestBy()`): an empty `by` would
  fall back to the owner's name in `collect()` and in `tools/merge_contributions.py`. The name lives in the view's `ctx`
  and is forgotten when the door is left. **Where it goes depends on whether `S.sup.langs` includes `'luo'`**
  (`guestBoxOn()`; the server trusts a key per language, so a key for English only sends Dholuo to the review like any
  helper's): without, `np_audio` with a new `stamp()` exactly as `keepRec()` (heard here at once, in the recorder's lists,
  in “Review and send”, sent with her next send and reviewed); with, the guest box `np_guest` (`{blob, mime, ts, warn,
  by}` under `id|luo`), a database of its own so the four readers of `DB.keys()` (`collect()`, `recScan()`, `sendCount()`,
  the start) never see it and `np_audio` keeps its version (a new version can hang while an old window is open). The box
  is in no lesson, list, counter, send or file. “N from guests: listen” on the Helpers page (only when not empty,
  `guestCount()`) opens `VIEWS.guestbox`: one row per clip (picture, Dholuo, English, the guest's name, ▶ Listen, ✓ Keep,
  🗑 Remove, the quick check's line); nothing plays by itself (#148); 🗑 asks first (`DEL_REC`, #268). ✓ Keep
  (`guestBoxKeep()`) moves it into `np_audio` with a new `stamp()` (without it a clip recorded before the last send would
  never go out) and its `by`, and never overwrites: an entry with a recording by now offers only Listen and Remove. “Review
  and send” names the box in one line and does not count it. Nothing about the agreement changed (#315). The merge, the
  Worker and the queue are unchanged; for the gap this leaves see section 9.
- **Spaced repetition** for words and letters: box 0–6, intervals 0/1/2/4/8/16/32 days, right → up, wrong → down.
  A review takes the most overdue first (#159, `reviewPick()`: oldest date `p.prog[id].d`, then the lower box; ties in random order), not a random pick: with more than 12 due, a random pick let some items wait far longer than 32 days.
  A date more than 32 days ahead (the largest interval: the clock was ahead when it was set) counts as today for `dueItems()`
  and the order of `reviewPick()` (`dueDay()`, #152); the stored date stays until the next answer sets a normal one.
- **The review 🔁 only asks what the child can already do** (issue #20), never by the item alone. One rule,
  `reviewModes(p, it)` in app_session.js (`canDo(p)` says what the child can do): a learner of English before stage C
  (B2 not passed) gets hear → tap the picture (`a>p`) and, for words made of letters whose lesson it passed, the Dholuo
  reading tasks (`n>p`, `p>n`, `kb`; choices only words it can read). English text and spelling (`n>t`, `a>t`, `p>t`, `sp`)
  only from stage C on, and always for learners of Dholuo. Letters (`lt`) and English letters (`abc`) come back as in
  their lessons. `reviewDue(p)` = due and solvable: the number on 🔁 (path, Play, Learners). Other due words wait
  (keep their date) until the child can solve them; with nothing solvable there is no 🔁 on the path and the Play tile is off.
- **The games in “Play” use the same rule** (issue #23, `gameSetup(p, game)` in app_views.js, built on `canDo(p)`):
  only words the child has met (`p.prog`), never filled up with unknown words; fewer than 4 (`GAME_MIN`) → the tile shows 🔒.
  Level `hear` (before it reads Dholuo): memory picture ↔ the same picture, the word is spoken (Dholuo, then English) when
  a pair is found; two players hear the word and tap the picture, in turns (only words with a voice). Level `read`
  (at least 4 met picture words made of letters it passed): memory picture ↔ Dholuo word, two players read the Dholuo word
  and tap the picture. Level `en` (stage C on, and learners of Dholuo): as before. Dialogues, stories and typing are
  🔒 and greyed (not hidden) until the course stage of their first lesson is reached (`stageReached`, or “all lessons open”).
  **The end of the memory game** (#227, decided by Philipp, 8 Dec 2026): after the last pair the card with 🎉, ↻ (a new
  game) and ▶ (back to “Play”) was under or behind the bottom bar at every window size, so a child who did not scroll
  saw no button. Now the card is low (`.mwon`: 🎉 40 px, little padding) and ↻ and ▶ stand side by side at every width
  (`.row2.rbtn`, as on the result screen); 12 cards and the card fit above the bar from about 740 px window height
  (360×740, 412×915: nothing moves; before #240 long English words could make the board up to 61 px higher). Where they do not fit (360×616, 360×560, 320×568, 1024×768) the page moves
  the card above the bar once, right after the last pair (`memEnd()`, smooth; at once with `prefers-reduced-motion`);
  the upper rows of the board may leave the window. The buttons then stand where the lowest row of cards just was, so
  ↻ and ▶ ignore taps for 0.8 s after the last pair (`memGo()`, `MEM_WAIT`; found by the review: a second tap started
  a new game before the child saw 🎉). The board while the game is played is unchanged.
  **Long words on the cards** (#240, from the review of #227, 8 Dec 2026): at level `en` a long word (“grandmother”,
  “maize and beans”, Dholuo month names under their picture) made its column wider than a third of the board (`1fr` does
  not shrink below the widest word): the right column was cut off by the window (the review: 210 of 400 games at 320 px,
  24 at 360 px, 17 at 412 px) and its rows got higher. Now the columns never widen (`.mem`: `repeat(3, minmax(0,1fr))`,
  4 from 700 px, as #228 for the choice cards) and `memFit()` (app_views.js, after each drawing of the board) fits only a
  card whose word (`.mct`) is wider than the card or whose picture and word are higher than the square: the word gets
  smaller, not below 14 px (`MEM_MIN`); then the card's side padding goes (`.wide`); a word still too wide breaks in its
  middle with a hyphen (`memBreak()`, a soft hyphen, so no single letter stands on a line; `.brk` breaks anywhere if a
  half is still too wide); then the lines come closer (`.tight`) and last the picture gets smaller (not below 20 px).
  Words that fit keep their size (15 px up to 375 px window width, 4vw above), and the cards stay squares of one size, so
  a tap hits the same card. Levels `hear` and `read` and the game itself are unchanged.
- **Reading check** modelled on EGRA (the Early Grade Reading Assessment used in Kenya): correct per minute for letter
  sounds, words, sentences, plus 4 spelling words. Stored per child with date (`p.checks`: `{at, r: {part: {ok, n}}}`).
  Issue #110 (decided by Philipp): **the material stays fixed, not tied to the path** (comparable over time; a child
  may know letters from school). **No stars** on the result (`VIEWS.chkres`: Erokamano! ✅). **Stop rule** as in EGRA
  (`CHECK_STOP` = 10, `chkCount()`/`chkNext()` in app_write.js): a part whose first 10 answers are all wrong ends
  (`stop: 1`, result 0); a stopped letters part skips the other parts (`skip: 1`, “not yet”) – by the result, not the
  path. `fast` per part counts taps < `SEEDS.fastMs` after the task appeared (`tapped()`); more than half → “maybe
  guessed (very fast taps)”, **only on the Learners page**, never for the child, numbers unchanged. `letters.miss`:
  letters missed and not right on their other item, in path order → “not yet: r, ny …” (at most 8). Each line shows
  ▲/▼ against the check before (`chkLine()`). “📏 due” on a row (`checkDue()`): last check older than 4 weeks, or none
  and a letter lesson finished; with none, *Anyalo somo* (`start 'C'`, no letter lessons) is due from the first day
  (#142: a baseline that shows whether the child really reads Dholuo); only learners of English reading (they have the check). Old checks without these
  fields show as before.
- **Small letters before capitals** in early booklets on purpose (capitals are taught later).
- **The toast** (`toast()`, `#toast`; #178, decided by Philipp, 7 Dec 2026, from #143 A2): it stands at the top under the
  header (`top: 64px`, also in lessons and above sheets) and never takes a tap (`pointer-events: none`). At the bottom it lay
  for 2.6 s over the next entry of the recorder after every “✓ Keep”, over “📤 Send now” at the end of a block, and in
  the review list over the buttons of the next item (a tap on “✓ Done” under it did nothing). At the top it may lie over
  the recorder's language chips or a lesson's prompt card for that time; a tap still reaches them.
- **Device-neutral wording:** say “device” (or “phone or tablet”), never just “tablet” – most users will have phones.
- **English UI labels are small and secondary**; children navigate by pictures. Dholuo UI text may be wrong – it is
  marked and checked by helpers like all content.
- **Uncertain Dholuo** is marked with a trailing `?` in the data files; helpers see those entries first.
- **Licences:** content and recordings CC BY-SA 4.0, code MIT, font SIL OFL 1.1. Helpers consent in the app before export.
- **Inclusion:** darkest skin tone, women in professions, a gender-neutral parent, a caring uncle, a story about two
  friends. (The rainbow 🌈 badge was “30 days in a row” and went with the streaks in #63; since #72 🌈 is the icon of “What things mean”.) Kept deliberately subtle (legal situation in Kenya); discuss before making it more explicit.

## 5. What the symbols and rewards mean
| | |
|---|---|
| 🌱 seeds | effort, not accuracy (#63, decided in #39): every finished lesson (also 🔁 review) 10, +5 the first time a lesson is finished; independent of right answers. Memory game +5, two-player win +5. The reading check pays nothing. All numbers in `SEEDS` (app_core.js). Plant (`PLANT`): the first sprout early, after about 9 lessons (`SEEDS.sprout` = 135), then one stage every `SEEDS.stage` = 600 🌱 (about 40 lessons; tuned for the 256 lessons the path had before #34, now 335 – re-tuned later, #39): 135 🌱, 735 🌿, 1335 🪴, 1935 🌳, 2535 🌳🍊, 3135 forest – temporary until the garden replaces it. “Pamoja” on the first screen adds up all children on the device (cooperation, not ranking). |
| 💧 | “you kept going”: +1 🌱 per item answered wrong and then right on its re-ask in the same lesson, shown small on the result screen (tap = bubble). No bonus when more than half of the lesson's answers were wrong taps on a choice less than 1 s after it appeared (guessing); never a penalty. |
| ☀️ ●●● | today's goal: 3 lessons, in the header (tap = bubble). When the third is done, the result screen shows a rising ☀️ 🎉 3/3 (▶ still goes on). Nothing else counts across days: no streaks (removed in #63, so a missed day never costs anything). |
| 📖 🎉 (result screen) | the first little book (#162): when a booklet (`BK`) is passed for the first time and no other booklet was passed before (`finishSession()` → `ses.res.firstBook`, learners of English only), a big rising 📖 🎉 above the stars, and `ins_book_done` (“You read your first little book!”) plays once in the home language (Dholuo recording only, none → silent; a tap stops it) instead of “Well done!”. Every other result speaks `ins_well_done` or, not passed yet, `ins_try_again` the same way (#29; on the path English → Dholuo nothing, #302). |
| ▶ / 🛤️ (result screen) | ▶ starts the next unlocked lesson (B/B2: only once passed, otherwise ↻ pulses). The white pill “🛤️ Yo / Path” below, with the same word as the bottom bar, goes back to the path. Not passed yet (B/B2, #163): only the big pulsing ↻ and the pill under it – no ✕ (a big ✕ under the stars reads as “wrong”). ▶ (not passed: ↻) is on the screen without scrolling at 360×616 and 320×568 (#163): ↻ and ▶ side by side from 320 px (`.rbtn`), 📖 🎉 and ☀️ 🎉 3/3 share one row above the stars when both show (`.res.two`), “+N 🌱” and “💧 +N 🌱” share a line, and so do the smaller plant and the seed count; the pill may be below the edge. |
| 🔁 N | words and letters due for review today that this child can solve (#20: before stage C only pictures, sound and the Dholuo it can read); tap = review session (max 12, up to 4 letters). |
| ⭐ | stars, 1–3 per lesson (best result counts). |
| 📚 | “known well”: items in box ≥ 3, i.e. answered right on several different days. |
| ✅ | lessons done (at least one star). |
| Badges | first lesson; 10/50/100 lessons; 50/200/500 words known well; used the microphone 5×; played together (two-player); one per finished stage. |
The ⚙ menu has the same explanations on its own page (“🌈 What things mean”, `VIEWS.legend`).
Seed economy: decisions and the pace table in `docs/seed-economy-review.md` (issues #39, #63). Still open: the garden and showing the skills.
**Skills** (issue #64, step 1 done): every graded answer also counts for one skill – 👂 `listen`, 📖 `read`, ✍️ `write`,
🗣️ `speak`, `en` (English words) – in `p.skill[s] = {ok, n, last}` (`last`: the last 50 answers as `1`/`0`, newest last,
so a view can show the recent state). The mapping is one table, `SKILL_OF` in app_core.js (`countSkill()`, called from
`exDone()`; 🗣️ from `X.sayNext()`: right = the child recorded, counted only on devices that can record). Picture
choices count by the language of their text (English → `en`, Dholuo → `read`, no text → `listen`). Nobody sees it yet:
step 2 (a plant per skill on “Me”, a line per child on the Learners page) waits for a design draft.

**For children there are no text labels.** On “Me” the stats show only icon + number, badges only the icon. Tapping
any of them (also the plant and ☀️ in the header, 💧 on the result screen) opens a small speech bubble (`tip()` / `tipText()` in
`app_views.js`) with one short Dholuo line (marked `?` until checked) and a kid-friendly English sentence, e.g.
“You collected 16 stars in your lessons”, “Not yet: 50 lessons. You can do it!”. New bubbles are English only until a Dholuo line is checked (💧 has none). Tap the bubble to close it.
Dholuo lines to check: *Iseyudo sulwe N! · Ing'eyo weche N maber! · Puonjri kawuono! ·
Isetieko puonj N! · Ipidho kodhi N! · Iyude! · Pok!* Idea for later: helpers record these lines so non-readers hear them
(the result screen already speaks, #29: `ins_well_done`, `ins_try_again`).

**Sentence building (🧩):** word tiles carry no punctuation (`bare()` in `app_session.js`), so “you.” and “you?”
never compete. The end mark of the target sentence is shown fixed at the end of the answer line, and after a right
answer the full sentence with all punctuation is shown. Distractors are compared case-insensitively.

## 6. How to work here
- `pip install fonttools`, `python3 build.py`, open `index.html`. The whole suite is `python -m pytest -q tests`.
- **Which tests before a push (#310, 12 Dec 2026).** An `@claude` run runs the test files it added or changed and the
  test files of the neighbourhood (every file in `tests/` that names a function, view, CSS class, element id or data file
  the change touches; `tests/test_lessons.py` when content changed), not the whole suite, and names them in its answer.
  Why: the whole suite ran three times per change (in the run, about 24 minutes on one machine; as the check `test` on the
  branch, started by the review job, about 9 minutes in four parts; in the coordination's joint test of all open pull
  requests), and the bot's own run pushed small changes past one hour (#303, #300, #302: 41, 69 and 73 minutes). The
  other two stay, and `ready-to-merge` is set only when both are green. The price: a break outside the neighbourhood
  shows only as a red check `test` at the pull request; the coordination fixes it in the bot's branch or asks for a
  second run, and notes the case in #38. Anyone working without the review job (a person, the coordination) runs the
  whole suite or waits for the check `test` at the pull request before asking for a merge.
- Every change that adds content must keep `tests/test_lessons.py` green (it plays every lesson).
- Never edit `src/data_community.js`, `index.html` or `audio/` by hand – they are generated.
- Keep `README.md` (public, English), `HELPERS.md` (for helpers in the village) and this file up to date.
- Small, reviewable pull requests. Philipp merges.
- **@claude in issues** (`.github/workflows/claude.yml`): Philipp (or anyone with write access) writes “@claude …” in
  an issue or PR comment – also from the GitHub phone app. Claude works on a branch, runs the tests and answers in the
  issue. Runs on Philipp's subscription (secret `CLAUDE_CODE_OAUTH_TOKEN`). If a run ends before its
  own push, the workflow step “Keep unpushed work on the branch” commits what is left on its `claude/…` branch (untested:
  check it before a pull request; such a branch is not reviewed automatically). **A run longer than one hour (#298):** the
  action's own access ends one hour after its start, so a run that finishes later can neither push nor update its
  comment, although its step ends with success (10 Dec 2026, #276). The same step then pushes the bot's own, finished
  commit with the job's token and gives the branch to the review as usual; the next step writes the bot's answer (the
  last comment update it tried and its final message, from the execution file) into the issue as a new comment by the
  workflow, whenever the bot's comment of that run does not say “Claude finished”. That comment starts with the mark
  `<!-- somo-run-answer -->`, by which `tools/review_prepare.sh` takes it as the builder's answer. Work that was not
  finished (a commit made by the step, or a bot step that did not end with success) is still kept without a review.
  Both steps are run with stand-ins in `tests/test_claude_keep.py`: keep workflow expressions in their `env:`. Feedback issues
  and `passed-on` issues (#166: a helper's correction or new word, quoted as code) are untrusted input: only the calling
  comment counts (both labels are named in the bot's and the reviewer's rules in `claude.yml`). Bigger or pedagogical questions: discuss in the claude.ai project.
- **The independent review** (job `review` in `claude.yml`, decided by Philipp, 8 Dec 2026). Whoever writes an issue and
  then checks its result checks against their own idea of it. So every finished run that pushed its own work is first read
  by the **other model** than the one that built it (issues labelled `writing`: Fable builds, Opus reviews; everything
  else: Opus builds, Fable reviews), in a new session that knows only the issue, the diff, the builder's answer,
  `CLAUDE.md` and this file. Three steps, the tools always taken from `main`, never from the branch under review:
  `tools/review_prepare.sh` measures with plain commands (the new or changed test files against the old code – a fixed
  bug needs a test that failed before –, the same files five times on the branch, the size of `index.html`; results in
  `.review/measured.md`); the model judges and looks at photos of the changed screens at 360×560, 360×616 and 320×568
  (`tools/review_shot.py`, which also measures what is below the window, squeezed, outside or small) and writes
  `.review/verdict.md`; `tools/review_pr.sh` opens the pull request with the verdict in its text and sets one label,
  `review-ok` or `review-findings` (no verdict: no label, and the text says “not reviewed”). The job can only read the
  repository: the reviewer never changes the branch, writes no comment and touches no issue. It starts “Tests” on the
  branch itself (`workflow_dispatch`), because a pull request opened by a workflow does not start other workflows. No
  review when a pull request for the branch is open already. A review alone, for a branch that exists: Actions → “Claude
  (@claude …)” → Run workflow, with the branch (and the issue number). Photos, logs and the verdict are kept 30 days as
  the run's artifact `review-<issue>`. The review decides nothing: the coordination tests all open pull requests together
  and sets `ready-to-merge`, Philipp merges only those.

## 7. Known limitations
- No Dholuo content is checked by native speakers yet (93 entries explicitly unsure; all may contain mistakes).
- Syllable/word recordings do not exist yet; the Swahili TTS stand-in is rough.
- Tested in desktop/emulated mobile Chrome with simulated touch; not yet on real low-end devices with children.
- **No look-behind in regular expressions** (`(?<=…)`, `(?<!…)`; from the review of #300): the app is one script, and a
  browser that cannot read one pattern (Safari before 16.4, so every iPhone or iPad that stops at iOS 15; Chrome before
  62) shows a blank page, also to a helper with unsent work on it. `tests/test_tts_apostrophe.py` reads `src/` for it.
  The same care as with `?.` and `??`, which the code does not use.
- Needs Chrome 88 (`aspect-ratio` 88, `inset` 87, `Intl.Segmenter` 87, flex `gap` 84, `clamp()`/`min()` 79); the CSS has
  fallbacks for sheets and big letters down to about Chrome 66 (#155): every `font-size:clamp(…)` has a plain px size
  before it (the value at 400 px width), every `width:min(…)` a plain width with a `max-width` (▶ was 26 px wide
  without it, a sheet as narrow as its text), `.modal` uses `top/right/bottom/left` instead of `inset`. Below 84 buttons
  touch (no flex `gap`), memory cards lose their square shape. Whether the village phones' browsers are that old is on
  the real-device list. `tests/test_low_end_css.py` simulates an old Chrome by making those declarations invalid.
- No endless animations (#155, battery): the pulse of the next lesson on the path (`pulse`) and of ↻ / ▶ (`.go.pulse`,
  `gopulse`) run 6 times, then stand still; with `prefers-reduced-motion` not at all. The red 🎙️ while recording in
  `say` pulses as long as it records (at most 8 s), not with `prefers-reduced-motion`.
- Learning pictures are files since #59 step 2, so they look the same everywhere. Twelve control icons (⚙ ✕ 🔊 ▶ …, #58) are
  files too (`design/icons/ui/`, `icon()`, section 3); the other controls are still the device's emoji; they have no people, so no skin-tone squares. A picture missing from Noto stays emoji text
  (`tools/vendor_pics.py` lists them). #118 swapped six pictures children misread: 😂 → 😆 *to laugh* (tears = crying),
  🧑🏿‍🎤 → 🎤 *to sing*, 🧔🏿 → 👨🏿‍🍼 *father* (no longer “father = beard”), 😫 → 🥱 *tired*, 🐛 → 🪱 *worm*, 👋🏿 → 🤝🏿 *to greet*.
  🤝🏿 is written with its skin tone in the data: 🤝 is not in `MOD_BASE`, or `tone()` would skip 🧑🏿‍🤝‍🧑🏿 *friend*.
- Progress lives only in the browser storage of one device; clearing browser data deletes it.

## 8. Open work
- **GitHub issues: status and order only in issue #38** (the only status list; update it when an issue is merged, decided or opened).
- **Tasks for people** (recording, testing on real phones, questions for the Dholuo speaker): Todoist, linked from the issues.
  The checks once done here (the issue path from a phone, the back gesture and ✎ Jokony in the installed app) are part
  of the dress rehearsal before the trip; the checklist for first contact in the village is #91.
- **Ideas that are not issues yet** (more in the claude.ai project doc `claude/todo-somo.md`):
  - **Independent review with fresh eyes:** performance on low-end Android (2 GB RAM, Chrome), memory of the tracing
    canvas, IndexedDB/storage quota with thousands of recordings, service-worker update edge cases, export file size
    limits, accessibility (contrast, touch target sizes), readability of the dense code for future volunteers.
  - **Fewer pull requests on big recording days** (batch sends).
  - **Aggregate reading checks:** include `p.checks` (anonymised: avatar + name chosen by the child) in the helper
    export and summarise them in `review/community-report.md` (per device, over time).
  - **Android APK** (Trusted Web Activity / Bubblewrap) for sharing by memory card or Bluetooth without internet.

## 9. Review of helpers' contributions (implemented in v5.0)
See “Community data – send and review” in section 3, README.md and worker/README.md. Decisions with reasons:
- **Always review** (Philipp's decision): pranks must never reach children; after the big recording session with the
  Dholuo super-helper only small amounts are expected, so review effort stays small.
- **Separate super-helpers per language**: Dholuo (native speaker) and English (Philipp). An English super-helper's
  Dholuo text goes to the Dholuo super-helper like anyone else's.
- **No AI judge and no home server**: decisions about Dholuo and voices are made by people; plausibility rules are
  deterministic. A Claude GitHub Action could later summarise or flag, but must not decide (prompt injection risk from
  untrusted submissions). The receiving point is a stateless Worker, not a polling agent.
- **Notification = a dot outside the helper area, “🔔 N to check” inside it** in the super-helper's app when online
  (no push service). Philipp's decision of 6 Dec 2026 (#147, from #143 A2a, protection of super-helpers): the device is
  shared with children, so ⚙ (on every screen) and the ⚙ menu show only a small dot; the number appears only behind the
  sum/PIN (Helpers page, review screen). A big number on children's screens puts pressure on the reviewer.
- **Admin feedback as GitHub issues** (v5.6, Philipp's decision): can be read, translated and discussed from
  anywhere and handed to a coding agent; public like the repo (the note's text), accepted for that.
- **No names in public, only “Helper N” and roles** (Philipp's decision of 6 Dec 2026, #149, from #143 A2a, protection
  of super-helpers; replaces “text and helper name” above): the public report (also in every inbox and deploy job
  summary), `review/queue.json` and feedback issues never say who wrote or decided something. A public “rejected by”
  between people who know each other can cause trouble in a village, and senders are often children who type their
  real name. A normal helper is a pseudonym per device (“Helper 1”, “Helper 2” …), so super-helper and admin still see
  that several sends come from the same device (repeated nonsense, a hard-working helper); super-helpers are a role,
  never a pseudonym. Kept: the thank-you list (`COMMUNITY.by`, the report's “Erokamano” table: names the helpers chose
  and agreed to), and `by`/`role` in what the app sends and in `contributions/` (a self-chosen nickname covers it).
  The Worker's pull requests and commits name only the role (“From the app: a helper” / “a super-helper (luo)”,
  Philipp's decision of 7 Dec 2026, #170): they are more visible than the file. Older pull requests keep their names.
  Dholuo/English super-helpers only get what they can answer with yes/no; nothing about app design lands on them.
- **No autoplay, folded notes, 🚩 on every item** (Philipp's decision of 6 Dec 2026, #148, from #143 A2a, protection
  of super-helpers): there is no filter for rude content (no word lists: people decide), and the device is shared with
  children. So in the review list nothing plays by itself (a joke or rude words would play out loud), a note shows its
  text only after a tap, and every item can be passed on as “not OK” without reading or hearing it in full. The
  listen-back after recording (#136) stays: that is the helper's own new clip, not someone else's. The admin can remove
  a passed-on edit, word or recording, never approve another language's text or voice. For a technical problem the
  admin can remove it as a GitHub issue (#166, Philipp's decision of 7 Dec 2026): label `passed-on`, quieter than
  `feedback`, because helpers' notes lead to issues more often and more urgently; same rules for names as above. A wrong answer after sending can
  still be fixed: a newer decision wins (`decide()`).
- **Guests on a super-helper's device for Dholuo** (#314): her device sends every Dholuo recording in `np_audio` live, so a
  guest's waits in its own box until she has listened and kept it (section 4, “The guest door”); the merge and “the newest
  accepted version wins” are unchanged, so if the main voice records a word later, hers wins by itself. **Named gap:** a
  second Dholuo super-helper device, or a list of published recordings that is out of date without internet (`hasAudio()`
  then does not know a newer one), can still accept a guest's version over a newer one recorded elsewhere. Acceptable with
  one such device in Boro.
- **PIN on super-helper devices** (v5.2, Philipp's decision): those devices are shared with children, who play around.
  Issue #49 (Philipp's decision): helper mode also ends when the learner changes, and “Send” needs the PIN again;
  the idle time stays 10 minutes.
