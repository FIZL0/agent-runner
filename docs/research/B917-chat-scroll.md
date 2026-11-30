# B917: a chat scrolled up, and new output (findings)

## The jump pill over the text ("1 new message (ctrl+End) ↓")

Drawn by the agent CLI (Claude Code) in its own screen, on the row above its input, not by the page.

- Tap to jump down: possible, and done. The pill is text, which takes no click (a click goes to the terminal as a
  mouse event, and Claude Code ignores it there). `feedClick` (agent_runner/page/090-chats.js) now checks the tapped row:
  while the screen shows the pill (`FD.foot.jump`) and the row is the pill (`feedJump`), it presses Ctrl+End
  (`ESC [1;5F`), the key the pill names. Test: tests/test_web_chats_pill_tap.py.
- Keep it off the text: not possible from the page. Claude Code places the pill on the last row of its scrolled
  region, over its messages; no padding the page adds moves it, as the page cannot draw space inside the agent's screen
  without resizing the session (which makes Claude Code redraw everything).

## Scrolling cut off when a message arrives while scrolled up

When the pill shows, the session is scrolled by Claude Code itself (its fullscreen view takes the wheel; the page
sends it wheel steps, `feedWheel`), and the page's own history (#feedpast, 092-history.js) does not stand in
(`pastMay` is false while `FD.jump`). What Claude Code keeps above its view is its own: on a new message it redraws
its list, and how far back it can scroll then is up to it. Reading the page's history code found no path that trims
the history's lines or moves its view while it is scrolled up (`pastTail` keeps the lines before the screen and the
scroll position; older pages go in above with the view held, `pastPut`). Not fixed in the page: it would need Claude
Code's scroll to keep its history, or the page's history to stand in while Claude Code's pill shows (a larger change:
file it as its own task if wanted).
