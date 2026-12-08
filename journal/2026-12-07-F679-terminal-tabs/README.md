# F679 Tools terminal, option C of concept K42: full screen with tabs

Next: try it on a phone (swipe, Ctrl on the soft keyboard inside the ttyd frame).

- Server: `term_places` op (project, home, each `task/*` worktree from `git worktree list`); `term_open` takes
  `where: task:ID`, only for a worktree git lists (no free paths). ttyd's fontFamily gets JetBrains Mono Nerd Font first.
- Page: the sheet's markup is fixed; tabs and each tab's frame/box are made once by `termDraw()` and kept, so a tab
  switch never reloads a ttyd page (that would start a new shell). Full screen via `#sheet:has(.termsheet)`.
  Sticky Ctrl/Alt apply to the next key-bar key, the next typed char in the box, and (by a capture listener in the
  same-origin frame) the next typed char in xterm. Sideways swipe sends arrow keys per 12px.
- Tests: `test_places` (git worktree tab, refused unknown task, font) and `test_page` (headless Chromium, stubbed fetch:
  full screen, + places, two tabs, Ctrl once, End ends only the shown tab).
- Tried: measuring the sheet with getBoundingClientRect failed while it slid in; offsetTop/Height instead.

**Not verified**
- Swipe and the Ctrl hook inside a real ttyd frame on a phone's soft keyboard: no touch device driven here (the
  iphone15 tool belongs to iFizBox's UI script); the logic runs only in the stubbed box-mode page test.
- The Nerd Font itself: it is not served, so it shows only where the device has it installed.
- The box (no ttyd) keeps the page's mono font: test_web_shared (C29) bars 'JetBrains Mono' from the run page; only the ttyd frame gets the Nerd Font.
