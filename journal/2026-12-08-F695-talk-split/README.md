# F695 chat list and detail on a wide screen

- `talkSplit()` (150-shared.js, called from needSplit on each render) adds a `#talklist` nav to `.shell` and toggles
  `.app.talksplit` while a chat is open; CSS (@container 1100px) gives the shell a third grid column (280px) for it.
- The main column itself narrows, so feedPlace/feedRoom (main.clientWidth, ResizeObserver on .main) follow with no
  change in 090-chats.js.
- Decision: the list shows the chats (c*) only, like the brief's "chat list"; agent windows open as before, one column.
- Checked: tests/test_web_talk_split.py (headless Chromium, 390 and 1280), and run shot screenshots at both widths.

**Not verified**: the lazy look (`:root.lazy`, 300px sidebar) by eye; its rule is written but not shot.
