# Seed economy (🌱) – review brief

Tracked in issue #39. This file is the working note for the review; decisions go into HANDOVER section 5 once made.
Nothing here changes the app yet.

## Today
- Lesson: `5 + right answers` seeds (`finishSession`, src/app_session.js). Memory +5, two-player win +10 (src/app_views.js).
- Plant: 🌰 0 · 🌱 30 · 🌿 120 · 🪴 300 · 🌳 700 · 🌳🍊 1500 · 🌳🌳🌳 3000 (`PLANT`, src/app_core.js).
- Pamoja (first screen): sum over all profiles on the device, one 🌳 per 150, at most 12 (`VIEWS.who`).
- Seeds never go down; repeating a lesson pays again; nothing after the last stage.

## Questions to decide (details in #39)
1. Too fast done? Days/lessons per stage for 1, 3 and 10 lessons a day.
2. Long-term goals after the last stage; link to course progress.
3. Motivation and fun: reward moment, gentler streak, fairness for slow learners.
4. Per profile: siblings on one device, new profile, reset, lost browser data.
5. Pamoja: cap of 12 trees, shared goal, whether anything may leave the device (opt-in only, Philipp decides).
6. Other: farming by repeating, +5 base, #34 shorter lessons, tracing/reading pay, two directions, docs and bubbles.

## Rules for any change
- Never lower a child's stage: keep earned seeds, only change how new ones are paid or what stages show.
- No loss, no ranking, no shop, no accounts, no analytics; everything stays on the device.
- New Dholuo text is marked with `?`.
- Update HANDOVER section 5, the helper guide (HELPERS.md) and the in-app bubbles (`tipText`) together.

## How to measure (to be done)
A throw-away script (not part of the app) that loads `PATH` from the built page, assumes an average of right
answers per lesson (e.g. 70 % and 95 %), and prints lessons and days until each `PLANT` threshold. Put the table here.
