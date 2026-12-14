# B1039 the terminal frame's swap into the history, measured

- Built a headless Chromium check (tests/test_web_chat_still.py, test_swap): the real page, a same-origin frame standing in
  for ttyd (a fake xterm term: buffer + 17px DOM rows whose last lines are the transcript's), /history answered with 60 messages.
- Steps read: first paint, history ready (see-through), armed by a touch, back live. At each: the page y of the screen's last line in the frame and in #pastrows.
- Result at 600x844 and 1280x844: frame line 381 at every step; the history's line 381 too (to 1/64 px); opacity see-through/history/see-through as meant.
- So no shift was found: not reproduced, no page code changed. The check stays in the gate to catch one later.
- Tried: first stub named its data `PAST`, which the page already declares (040-talk.logic.js): the page script died; renamed SAID.

**Not verified**
- A real ttyd/xterm.js frame (its canvas/DOM renderer, font load timing) is not in the harness: xterm.js is not vendored in the repo; the fake rows are fixed 17px.
- Real phone (Safari, keyboard open) not tried: needs the device.
