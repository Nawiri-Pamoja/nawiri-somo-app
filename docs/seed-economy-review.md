# Seed economy (🌱) – decisions and pace

Tracked in issue #39 (review) and #63 (first changes, decisions A, C, D-bonus of #39). HANDOVER section 5 has the
short version. Still open: the garden (replaces the plant) and the skill view.

## Decided and implemented (#63)
- **Seeds pay for effort, not accuracy.** Every finished lesson (also 🔁 review) gives `SEEDS.lesson` = 10 🌱,
  plus `SEEDS.first` = 5 the first time a lesson is finished. Right answers do not change it; stars (⭐, accuracy)
  and the 2-star gate in reading and writing stay as they were. This also settles #34: shorter lessons pay the same
  per lesson.
- **Games stay small:** memory game +5 (`SEEDS.game`), two-player win +5 (`SEEDS.duel`). The reading check pays nothing.
- **“You kept going” 💧:** +1 🌱 (`SEEDS.kept`) per item answered wrong and then right on its re-ask in the same
  lesson, shown small on the result screen. **No bonus for guessing:** if more than half of the lesson's answers were
  wrong taps on a choice (pick, question, first sound/choice, true/false) less than 1 s (`SEEDS.fastMs`) after the
  exercise appeared, there is no 💧 bonus. Never a penalty.
- **No streaks.** 🔥, “days in a row” (header, “Me”, result screen, bubbles, the badges 3/7/30 days) and the stored
  `p.streak` / `p.best` are gone. Only ☀️ (3 lessons today) counts per day; a missed day costs nothing.
- **Plant stages:** the first sprout comes early, after about 9 lessons (`SEEDS.sprout` = 135 🌱), so the idea is clear
  at once (Philipp, 4 Dec). After that one stage every `SEEDS.stage` = 600 🌱 (`PLANT` is computed from both):
  🌰 0 · 🌱 135 · 🌿 735 · 🪴 1335 · 🌳 1935 · 🌳🍊 2535 · 🌳🌳🌳 3135. Temporary until the garden replaces the plant.
- All numbers are in `SEEDS` in `src/app_core.js`. No migration (no learners yet, HANDOVER section 0).

## Pace (measured on the built page, Dec 2026)
The path has 256 lessons (A 14, B 81, B2 22, C 21, D 29, E 26, F 24, G 11, H 28). Children who learn Dholuo from
English start at C (139 lessons). Each lesson finished once, without reviews, repeats or games:

| stage | seeds | lessons (no 💧) | lessons (2 💧 per lesson) | days at 1 / 3 / 10 lessons a day (no 💧) |
|---|---|---|---|---|
| 🌱 sprout | 135 | 9 | 8 | 9 / 3 / 1 |
| 🌿 plant | 735 | 49 | 44 | 49 / 16 / 5 |
| 🪴 young tree | 1335 | 89 | 79 | 89 / 30 / 9 |
| 🌳 tree | 1935 | 129 | 114 | 129 / 43 / 13 |
| 🌳🍊 fruit tree | 2535 | 169 | 150 | 169 / 56 / 17 |
| 🌳🌳🌳 forest | 3135 | 209 | 185 | 209 / 70 / 21 |

The whole path gives about 3840 🌱 (15 per lesson) plus 💧, reviews (10 each) and games, so the forest comes near the
end of the path. Pamoja (first screen) still shows one 🌳 per 150 seeds of all children, at most 12 – to be looked at
with the garden.

## Rules for any change
- Never lower a child's stage once learners exist: keep earned seeds, only change how new ones are paid or what stages show.
- No loss, no ranking, no shop, no accounts, no analytics; everything stays on the device.
- New bubble texts for children in English only; any new or changed Dholuo line is marked with `?`.
- Update HANDOVER section 5, the helper guide (HELPERS.md), the helper area (“What the symbols mean”) and the in-app
  bubbles (`tipText`) together.
