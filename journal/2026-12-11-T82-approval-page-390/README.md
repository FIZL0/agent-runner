# T82: approval page look at 390px

Built a pitch page with the test_pitch fixtures (two changes, a 200-char diff line, long code words) and took
`run shot --width 390` (light, folded) and `--dark` with the diffs opened.

Found: with a diff opened, the whole page went 1563px wide: the article is a grid whose item (`details.diff`)
had min-width:auto, so the `pre`'s long line stretched the card instead of scrolling inside the pre.
Fix: `article{grid-template-columns:minmax(0,1fr)}` in pitch.STYLE. After: page 390px wide, the long line
scrolls in its own box (the shot tool still lists `span.a` inside the scrolling pre, which is expected).
Text, code commands and titles wrap fine; dark mode reads well. Test line added in test_titles.

**Not verified**: a real phone (iOS Safari) — headless chromium only.
