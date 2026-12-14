# B1021: an opened chat jumps while it loads

Next: try a long old chat on the phone with a live session; if the terminal's own first draw (or the history overlay) still moves, measure that with the real ttyd frame.

## What I found
- A chat with a session shows a stand-in (its latest words) and then the terminal, both placed on the message box's dock.
- The dock's late parts (the task card and the model chip) come from /live, which was only asked once the
  terminal's socket was up (feedUp → liveLoad). So the words showed first, then the card came and pushed them up
  (or, before the terminal drew, covered them), and the terminal's place moved with the dock.
- A second race: the stand-in's words were drawn before the dock of the same draw, and --feeddock was set a frame
  later, so on desktop the words showed low and then moved.

## What I did (agent_runner/page/090-chats.js)
- liveFirst: /live is asked as soon as the chat opens; the stand-in shows "Loading…" and the terminal's first draw waits
  for it, at most LIVE_HOLD (1.2 s), then shows anyway.
- feedSkin places the stand-in on the dock in a microtask, before paint.
- tests/test_web_chat_open_still.py: headless Chromium at 390 and 1280 px, stubbed fetch (feed at 150 ms, /live at 500 ms);
  samples the stand-in's last line and the dock top every 16 ms.

Before (main's 090-chats.js): before.txt, the last line moves 536→342 (390px) and 745→592 (1280px), dock 548→354.
After: after.txt, one position from first paint on, dock whole. Ran 5× in a row, all pass.

Tried and failed: sampling with requestAnimationFrame under --virtual-time-budget was flaky (no frames, empty result); setTimeout(16) is steady.

## Not verified
- The real terminal (ttyd/xterm) path: the test has no live session; the hold on feedDrawn is checked by reading only.
- The task card's own auto-minimize after 4 s (F584a) still shrinks the dock later and moves the session down; that is
  a deliberate earlier design, left as is.
- 092-history.js (the history overlay) and 189-lazy.js were not changed: the overlay is see-through at rest, no shift found there.
- Images in history and a real phone: not checked (no device here).
