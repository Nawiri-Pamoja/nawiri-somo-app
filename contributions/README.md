# Contributions from helpers

Everything here becomes part of the app – but only after review (see `tools/merge_contributions.py`).

| Folder | What | Goes live |
|---|---|---|
| `inbox/` | sent with **📤 Send** in the app, stored here by the receiving Worker (`worker/`) via pull request | super-helpers' own work for their language directly (except recordings the automatic checks flag: they wait for a listen); everything else after a super-helper said yes |
| `unreviewed/` | exported files from helpers you do not know well, uploaded by hand | after a super-helper said yes |
| anywhere else, e.g. `2026-12-boro/` | files **you** upload by hand (on github.com: open the folder → *Add file* → *Upload files* → *Commit*) | directly – only put files here you trust |
| `audio/luo/<entry-id>.m4a`, `audio/en/…` | recordings made outside the app | directly, they win |

- Sending the same thing again is fine: duplicates are recognised.
- What waits for review is in `review/queue.json` (published with the app; super-helpers' apps load it) and in
  `review/community-report.md` / the workflow summary, together with the thank-you list and what was rejected. Both
  name nobody outside the thank-you list: a helper is “Helper N” (one number per device), a super-helper a role (#149).
- Do not edit files in `inbox/` by hand. To undo a mistake, a super-helper answers in the app; in an emergency,
  delete the file and commit.

By sending or exporting, helpers agreed to publish their work under CC BY-SA 4.0 (see `../LICENSE-CONTENT.md`).
