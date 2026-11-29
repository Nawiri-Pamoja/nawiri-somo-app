# Tests

```
pip install pytest playwright fonttools
python -m playwright install chromium
python -m pytest -q tests          # about 3 minutes
```

| File | What it checks |
|---|---|
| `test_lessons.py` | every lesson of the path plays to the end in both directions; every reading booklet only uses letters taught before it |
| `test_writing.py` | tracing accepts correct and shaky strokes; wrong direction, scribbles and writing off the lines are caught |
| `test_course.py` | 2-star mastery rule (and the way out after 3 tries), letters in the daily review, the timed reading check |
| `test_contributions.py` | two helper devices export → merge → build → a fresh device gets corrections, new words, voices and the thank-you list; works offline; an update downloads only the changed recording |

`.github/workflows/tests.yml` runs them on every push and pull request. `CHROME=/path/to/chrome` uses an installed browser.
`js/play_all.js` is the lesson player used by `test_lessons.py`.
