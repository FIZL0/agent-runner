# B1035: thin chat column on a wide window

Cause: with the keys layout (lazyrunner) on and a chat open on a window ≥1100px wide, F695's list-and-detail grid
(300px · 280px list · rest) puts the chat in column 3, but 189-lazy.css's `:root.lazy .main{grid-column:2}` has the same
specificity and comes later, so the chat sat in the 280px list column and column 3 stayed empty (the screenshot).

Reproduced: extended tests/test_web_talk_split.py with a `#lazy` pass; on main it failed with main `{left:300,width:280}`.
Fix: one rule in 150-shared.css, `:root.lazy .app.talksplit .main{grid-column:3}`; the test passes at 390 and 1280, both layouts.

**Not verified**: the person's own browser/window by hand (headless Chromium test only).
