# Icons

Our own icons replace the emoji step by step. They are designed in the design system (claude.ai) and arrive here by pull request.

- `ui/`: control icons (navigation, status, settings). 48 × 48, line style, 4 px rounded lines, one colour by its job.
  **Since 9 Dec 2026 (#58): twelve icons of Tabler Icons** (MIT, `LICENSES.md`), an interim set until the designer draws
  our own. They are drawn on 24 × 24 with 2 px lines, which is the same line at half the size, and take the colour of
  their control (`stroke="currentColor"`). One is filled: `next` (▶, the big go-on button, #275) is Tabler's filled
  triangle (`fill="currentColor"`), chosen by Philipp over an arrow and the triangle as a line. A further icon comes with the pull request that calls its `icon('name')`:
  every file is embedded in `index.html`, used or not.
- `pic/`: picture icons for words and rewards. 96 × 96 with an 8 px margin, flat and colourful, at most four colours, `ink` outline.
- **Files:** SVG only. Colours as `fill`/`stroke` attributes. No `<style>`, no text, no fonts.
- **Names:** English, lower case, like the app's item id (`ani_goat.svg`) or the control's job (`ui/settings.svg`).

Missing an icon? Open an issue with the label `design`. See `../DESIGN.md`.
