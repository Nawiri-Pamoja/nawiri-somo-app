# Control icons: the emoji in the app's controls (issue #58, step 1)

Every emoji (and emoji-like symbol) that the app uses in its **controls**: navigation, status, buttons, settings.
Not here: the pictures of words, topics, booklets, dialogues and stories (they become picture icons in `pic/`, see the end).
This is the list the control icons in `ui/` are drawn from (48 × 48, line style, one colour by its job: `../DESIGN.md`).

- **Counted from** `src/app_*.js`, `src/app.css` and the stages in `src/data_read.js` on 4 Dec 2026 (main at `55fea1a`).
- **Name** is only a suggestion for the file in `ui/` and for `icon('name')` (English, lower case, by the control's job).
- **Places** = places in the code (comments not counted). A place inside the header, the bottom bar or the lesson
  frame is seen on almost every screen, so “Seen” says how often a child or helper meets it.
- **Who:** 👧 children · 🛠 helpers (adults' area, contribution menu) · ⭐ super-helpers only.
- `.class` = the class of the element, to be kept when the emoji becomes an icon (tests use them).

About 95 different symbols in all (with the rewards in section 4, without the animals). Some carry several jobs, and some jobs have two symbols: see “Same symbol, different jobs” below.

## 1. Start set (named in #58)

### Bottom bar (inside a profile: Path, Play, Words, Me) – `#nav`, `app_views.js` `render()`

| Emoji | Name | Means | Where | Places | Who · seen |
|---|---|---|---|---|---|
| 🛤️ | `path` | the learning path (“Yo / Path”) | bottom bar tab; on the result screen the white pill “🛤️ Yo / Path” back to the path (`.topath`) | 2 | 👧 every screen with the bar |
| 🎲 | `games` | games (“Tugo / Play”) | bottom bar tab | 1 | 👧 every screen with the bar |
| 📖 | `words` | the dictionary (“Weche / Words”) | bottom bar tab (📖 has other jobs too, see below) | 1 | 👧 every screen with the bar |
| *animal* | – | “An / Me” | the 4th tab shows the child's own animal (picture icon, see the end) | – | 👧 |

### Header – `#hdr`, `app_views.js` `render()`

| Emoji | Name | Means | Where | Places | Who · seen |
|---|---|---|---|---|---|
| ⚙️ | `settings` | adults' area (helpers, learners, settings), behind the sum or PIN | header right on every screen except lessons and two-player (`.hgear`, `helperGate()`), with the super-helper count as a number badge (`.gbadge`); also “⚙️ Settings” (jump chip and heading in the adults' area) | 3 | everyone · every screen |
| 🔥 | `streak` | days in a row with a lesson | header (inside a profile, tap = bubble); “Me” stats; result screen “🔥 N”; bubble text “Your best: N 🔥”; badge “3 days in a row”; explanation in the helper area | 6 | 👧 every screen in a profile |
| 🌱 | `seeds` | seeds (the child's points) | header: the **first symbol of the current plant stage** (🌰 🌱 🌿 🪴 🌳) + number (`plantOf()`); result screen “+N 🌱”; “Me” under the plant; learners list; main menu “Pamoja” before the first tree; explanation | 7 | 👧 every screen in a profile |
| ☀️ | `today` | today's goal: 3 lessons (the three dots are CSS, `sunDots()`) | header with dots (`.hday`, tap = bubble); result screen when the goal is reached: rising ☀️ “🎉 3/3” (`.sungoal .sun`); learners list “☀️ today”; explanation | 6 | 👧 every screen in a profile · 🛠 |

### Lesson frame and the most frequent buttons

| Emoji | Name | Means | Where | Places | Who · seen |
|---|---|---|---|---|---|
| ▶ | `next` | go on, next | the big round button of every exercise (`.go`, `nextBtn()` in `app_session.js`); result screen: next lesson; memory game won; reading check end; writing board after 3 misses (`.skip.wnext`); dialogue “✓ ▶”, story “❓ ▶” | 9 | 👧 every exercise |
| ▶ | `play` | play a recording | say exercise: own recording (`.bigspk.mine`); 🛠 outbox, review (“▶ Dholuo”, “▶ English”, “▶ the one in the app now”, `.bigspk.sm`), recorder (“▶ Listen”, ▶), settings “▶ test English / Dholuo” | 8 | 👧 say exercise · 🛠 |
| ✕ | `close` | stop, leave | lesson top left (`.x`, `quitSession()`); dialogues and stories top left (`xBack()`); result screen after a failed try (back to the path, `.go.alt`); two-player middle (`.dmid`); the locked memory game (`gameLock()`); the letters sheet of stage B (`litSheet()`) | 4 | 👧 every lesson |
| 🔊 | `listen` | hear it | in nearly every exercise (`.spk`, `.bigspk`, `.wt` on the writing board); Dholuo button with the label “Dholuo” (`.spk.luo-b`, Dholuo colour); dictionary rows (English and Dholuo); dialogue bubbles; true/false; letter intro key word; 🛠 “Check the Dholuo”; voice info in the helper area | 18 | 👧 every exercise |
| 🔁 | `review` | words and letters due for review today | path: “🔁 N to review” (`.due`); Play tile “Review”; learners list “🔁 N”; bubble text; explanation. Also the path node of letter-review lessons (LR) and the start choice “I speak English” (other jobs, see below) | 8 | 👧 path, Play |
| ✎ | `edit` | correct, help (helpers) | “✎ Jokony” top right of every exercise (`.km`, contribution menu); the pen on exercises with “Quick edit” (`.pen`) and in the menu rows (`.kmpen`); “✎ Quick edit: on/off” and its bubble; dictionary rows (helper mode); recorder (`.pen`, “Wrong text? Tap ✎”); buttons “✎ Fix it”, “✎ Fix it now”, “✎ Correct is …”, “✎ Rename”; outbox “✎ Corrections”; adults' area “✎ Helpers” (jump chip and heading) | 16 | 👧 sees “✎ Jokony” in every exercise · 🛠 |

## 2. Other lesson controls (children)

| Emoji | Name | Means | Where | Places |
|---|---|---|---|---|
| ↻ | `again` | try again | result screen (pulses when the lesson is not passed yet, `.go.pulse`); memory game; two-player. 🛠 “↻ Try again” (send), “↻ Again” (recorder) | 6 |
| ✓ | `ok` | check / done | say exercise next (✓); type exercise “check” (`.go`); writing board “check” for free writing (`.wt.wchk`); dialogue end “✓ ▶”; dictionary marker “checked” after a word; 🛠 buttons ✓ Save / Done / Right / Good / This one / Keep / Correct / Check the Dholuo, toasts “Saved ✓” | 21 |
| 🎙️ | `record` | record your voice | say exercise (`.rec`); “🎙️ ?” = no Dholuo voice yet (letter intro, `.novoice`); toasts; 🛠 “🎙️ Record Dholuo / English”, outbox “🎙️ Recordings”; badge “I used my voice” | 9 |
| ⏹ | `stop` | stop recording | say exercise while recording (`.rec.on`) | 1 |
| 👀 | `show` | show me how | writing board: demo (`.wt`); lesson hint “meet” | 2 |
| ↺ | `clear` | start the letter again | writing board (`.wt`) | 1 |
| ⌫ | `delete-key` | delete the last letter | on-screen keyboard (`.key.del`) | 1 |
| ✅ ❌ | `true` `false` | right / wrong (answer) | true/false exercise answer buttons (`X.tf`); lesson hint “tf”; reading check text “then ✅ or ❌” | 3 each |
| 👁 | `translate` | show the other language | stories: chip “👁 Dholuo / English” | 1 |
| ❓ | `questions` | questions about the story | story end: “❓ ▶” (start the questions); lesson hint “q” | 2 |
| ● ○ | `found` | found / still to find | find exercise: counter under the letter | 1 |
| ∅ | `none` | zero things | counting exercise when the answer is 0 (`.zero`) | 1 |
| ⌨️ | `type` | type here | type exercise: placeholder of the input field; lesson hint “type”, “kb” | 3 |
| ⏱️ | `timer` | timed part | reading check: part screen “⏱️ 60”; lesson hint “part” | 2 |

**Exercise hints** (`.hint` in the lesson top bar, `HINT` in `app_session.js`, one line, shows the kind of the current exercise):
📖 book · ⏱️ reading-check part · 👀 👂 meet · 👆 pick and choose · 🧩 build · 🔗 match and blend · 🎙️ say · 🔤 👂 letter intro ·
✍️ write · ⌨️ type and keyboard · ❓ story question · 🔍 find · ✅ ❌ true/false. (👆 and ✍️ get the skin tone via `tone()`.)

**Reading check parts** (`CHECK_PARTS` in `app_write.js`, intro of each part): 🔤 letters · 📖 words · 📜 sentences · ✏️ writing.

## 3. Path, Play, dictionary, main menu (children)

| Emoji | Name | Means | Where | Places |
|---|---|---|---|---|
| 👂 ✏️ 🔤 🖼️ 💬 🧩 🏫 💻 🌟 | `stage-…` | the stages: Listen, Read and write, English letters, First words, Talk, Sentences, School and world, Computer, Treasure of words | path: stage tabs (`.stages`) and heading (`.sthead`); badges “… finished” on “Me”. Set in `STAGES` (`data_read.js`), 🌟 in `app_core.js` | 1 each (+2 for 🌟) |
| 🔒 | `locked` | lesson not open yet | path node (`.node.lock`); 🛠 PIN sheet and PIN screen | 4 |
| ⭐ ☆ | `star` `star-empty` | stars of a lesson (1–3) | path node (`.ns`); lists of dialogues, stories, typing; result screen (`.stars`, missing ones `.off`); two-player score (`.dsc`) | 6 |
| 🔁 📖 👁️ 〰️ ➰ ⌨️ 🧩 🏃 👥 ⭐ | `unit-…` | lesson kinds set in code: letter review, read sentences (fluency), little words, lines, curves, typing, sentence pattern, doing-words, one and many, our own words | path nodes (`.ne`); the other nodes show a word/topic/booklet picture or the letter itself | 1–2 each |
| 🔁 🧩 🤝 💬 📚 ⌨️ | `game-…` | Play tiles: Review, Memory, Two players, Dialogues, Stories, Typing | “Play” (`.tile .e`) | 1 each |
| ? | – | hidden card | memory game card back (`.mc`, plain text) | 1 |
| 🔍 | `search` | search | dictionary: placeholder of the search field | 1 |
| ★ | `all` | all topics | dictionary: first topic chip (the other chips show topic pictures) | 1 |
| + | `add` | new learner | main menu (`.av.new`, plain text) | 1 |
| ‹ | `back` | back | new learner steps; 🛠 “‹ Helpers”, “‹ Back”, “‹ Back to the lesson” (`.small-link`) | 9 |
| 👋 | – | “choose your animal” | new learner, step 1 heading (with `tone()`) | 1 |
| 🐣 📖 🔁 | `start-…` | start choice: I am new / I can read / I speak English | new learner, step 2 (`.starts`) | 1 each |

## 4. “Me”, bubbles and rewards (children)

| Emoji | Name | Means | Where | Places |
|---|---|---|---|---|
| ⭐ 📚 🔥 ✅ | `stars` `known` `streak` `done` | stars, words known well, days in a row, lessons done | “Me” stats (`.stats`, icon + number, tap = bubble `tip()`); same icons in the bubbles and the explanations in the helper area | 3–5 each |

Rewards are **picture icons** by `../DESIGN.md` (“Bild-Icons: Lernwörter, Belohnungen”). They are listed here because they sit
in the same code, but they are not drawn in the line style unless the design system decides otherwise:

- **Plant** (`PLANT` in `app_core.js`, “Me”, main menu, header, bubble): 🌰 seed · 🌱 sprout · 🌿 plant · 🪴 young tree · 🌳 tree · 🌳🍊 fruit tree · 🌳🌳🌳 forest. Main menu “Pamoja”: one 🌳 per 150 seeds of all children.
- **Badges** (`badges()` in `app_core.js`, “Me” `.badges`): ⭐ first lesson · 🎒 10 · 🏅 50 · 🏆 100 lessons · 🔥 ☄️ 🌈 3/7/30 days in a row · 📗 📘 📚 50/200/500 words · 🎙️ used my voice · 🤝 played together · one per stage (stage icons above).
- **Moments:** 🎉 (goal reached, memory won, “all checked/recorded”) · 💪 “Tem kendo!” (with `tone()`) · 🏆 / 👏 two-player winner / other player · ⭐⭐⭐ end of the reading check.

## 5. Adults' area, sending, review, recorder (helpers)

| Emoji | Name | Means | Where | Places |
|---|---|---|---|---|
| ✎ 👥 ⚙️ | `helpers` `learners` `settings` | the three parts of the adults' area | jump chips (`.ajump`) and headings | 2 each |
| 📖 | `guide` | the guide for helpers; find a word | “📖 The full guide for helpers”, “📖 Find a word and fix it” | 2 |
| 📤 | `send` | send to Nawiri Pamoja | “📤 Review and send”, “📤 Send now”, “📤 Send all N”, “📤 Send my answers”; sending sheet picture | 7 |
| 💾 | `save-file` | save as a file | “💾 Save as a file”, “… instead” (no internet, failed send) | 3 |
| 📥 | `import` | import a file | “📥 Import” | 1 |
| 📦 | `export-all` | everything again as a file | chip in the helper area | 1 |
| 💬 | `note` | a note (idea, mistake, problem) | “💬 Something else” (contribution menu), “💬 Write to Nawiri Pamoja”, outbox “💬 Notes”, review options, toasts. Also: Play tile “Dialogues” and stage “Talk” | 9 |
| 🔔 | `to-check` | things for a super-helper to check | “🔔 N to check” (helper area, two places); outbox “🔔 Your review answers”. On ⚙ only the number is shown. (`revBadge()` in `app_send.js` would show “🔔 N” but is not used.) | 4 ⭐ |
| ⭐ | `super-helper` | “you are a super-helper” | note in the outbox and the helper area; toast after the key is verified. (The toast “Added ⭐” after adding a word means “our own words”.) | 3 |
| ☑ ☐ | `checkbox-on` `checkbox-off` | switch on / off | settings toggles (`tg()`), English device voice, skin tone, consent; “☑ Yes, I agree – send” | 5 / 4 |
| ⚠ | `warning` | missing | “⚠ none” (no English device voice), voice info and settings | 2 |
| 📲 | `install` | install the app | “📲 Install on this device” | 1 |
| 📏 | `reading-check` | reading check | learners list: “📏 Reading check” (`.chkb`); explanation | 2 |
| ⋯ | `more` | more for this learner (rename, animal, delete) | learners list (`.spk.sm.more`, `pMenu()`) | 1 |
| 🗑 | `delete` | delete / take out | “🗑 Delete” learner; outbox: take out an entry; recorder: delete a recording | 3 |
| ↶ | `undo` | take back | outbox: take back a review answer; review: “↶ undo” | 2 |
| ✗ | `no` | wrong, dismiss | review: “✗ Dismiss”, “✗ Wrong”, “✗ Not good”, “✗ None”; toast after a wrong sum or PIN; outbox answers; “🎙️ ✗” (microphone failed) | 8 |
| ↪ | `forward` | pass on to the admin | review: “↪ To the admin”; toast; outbox answers | 3 ⭐ |
| 🐙 | `issue` | becomes a GitHub issue | review (admin): “🐙 Make an issue”, “🐙 Make the issue”; toast; outbox answers | 4 ⭐ |
| › | `later` | later / skip | review “Later ›”, check and recorder “Skip ›”, contribution menu “N to send ›” | 6 |
| ● ■ | `rec` `stop` | record / stop (recorder) | recorder “● Record”, “● Record again”, “■ Stop” | 1 each |
| ▲ ▼ | `up` `down` | better / worse than last time | reading check results table | 1 each |
| 🤝 📶 📱 ⏳ 😕 ✅ 🎉 🔒 | `sheet-…` | big picture on top of a sheet: consent question, no internet, mobile data, please wait, not sent, sent / nothing new, all checked, PIN | send and review sheets (`.pic.lg`) | 1–3 each |

## Same symbol, different jobs (and the other way round)

For the designer: today one emoji often does two jobs. Each job may need its own icon.

- **▶** = “next” (the big button) and “play a recording”.
- **🔁** = review due (path, Play) · letter-review lesson on the path · “I speak English” (start choice).
- **📖** = Words tab · read-sentences lesson · “I can read” · the helpers' guide · reading-check part “words” · hint “book”.
- **✓** = check my answer · done/save · “checked” marker in the dictionary. **✅** = true / lessons done / sent.
- **✕** (close) and **✗** (wrong, dismiss) look alike but mean different things; **❌** = false in true/false.
- **⭐** = stars · super-helper · our own words (also “Added ⭐”). **👁** = show translation (stories) · little words (sight words).
- **💬** = note · dialogues · stage “Talk”. **🧩** = memory · build · sentence patterns · stage “Sentences”. **🔤** = stage “English letters” · letter intro · reading-check letters.
- Record has two symbols: **🎙️** (say exercise) and **●** (recorder). Stop has two: **⏹** (say exercise) and **■** (recorder).
- Again/back has three arrows: **↻** try again · **↺** clear the writing board · **↶** undo.

## Not in this list

- **Pictures** of words, topics, booklets, dialogues and stories (`data_*.js`): they also appear on path nodes and as topic chips, but they are picture icons (`pic/`).
- **Fallback pictures of items** set in `app_core.js` (shown where a word picture would be): 💬 phrases, ⭐ added words, 🏃 doing-words, ❓ story questions, 👁️ little words.
- **The 16 animals** for learners (`AVS` in `app_views.js`: 🦁 🐘 🦛 🐊 🐒 🐇 🐢 🦒 🦓 🐟 🐦 🐝 🐸 🦆 🐐 🐄): picture icons, shown on the main menu, in the header, in the bottom bar (“Me”) and in the adults' area.
- **Text characters:** · … → – “ ” × = (e.g. the helper sum “3 × 4 = ?”, “c + h → ch” in the letter intro).

## For step 4 (into the app)

`icon('name', 'emoji')` (`src/app_core.js`) shows `ui/<name>.svg` where it is called and the emoji while that file is missing.
Called today (8 Dec 2026): `settings`, `path`, `games` (renamed from `play`, which stays for ▶ play a recording), `words`,
`close`, `next`, `again`, `edit`, `listen`, `record`, `stop`, `show`. Every other place still writes its emoji.
Since 9 Dec 2026 all twelve have a file in `ui/` (Tabler Icons, `LICENSES.md`); `next` (▶) is the filled triangle (#275).
Since #285 (10 Dec 2026) every ▶, ↻ and ✕ of the rows `next`, `again` and `close` that children see draws its icon: besides
`nextBtn()`, the result screen and the lesson's ✕ also the memory game won (↻ ▶), the two-player middle bar (✕, after a win
✕ ↻), the writing board's grey `.skip.wnext`, dialogue “✓ ▶”, story “❓ ▶” (✓ and ❓ stay text) and the reading check's end; and three ✕ the issue's table had missed:
top left of every dialogue and story (`xBack()`), the locked memory game (`gameLock()`) and the letters sheet (`litSheet()`).
Still the emoji: every ▶ of `play` (a recording), ↺ `clear`, and the helpers' “↻ Try again” / “↻ Record again” / “↻ Again”.
`tests/test_control_icons.py` checks that every name passed to `icon('…')` in `src/*.js` has `ui/<name>.svg` and every file
there is called (so a name is always written out in the call, never a variable).


Tests that find buttons by their emoji text and must change with them:
`test_guide.py` (📖), `test_header_adults.py` (🔥 ☀ ⚙ 🔁 📏 ‹), `test_nav_feedback.py` (💬 ✓ ✎ ↪ 🐙), `test_send.py` (📤 ✓ ✗ ☑ 🔔).
Better: give those buttons a stable class or `aria-label` first, so replacing the emoji does not break the tests.
