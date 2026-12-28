# T218: session shot harness

Added `tests/_session_shot.py`: `shoot(width, lines, png)` starts ttyd on an sh script that prints `lines` (RULE = a rule
as wide as the terminal; `claude_end()` gives a Claude Code turn-end screen) and waits; a small server serves the real run
page (snapshot stubbed: one live chat c1 and the controls), `terminal/c1`, `feed/c1`, and /t/TOKEN/c1/ through
`session_frame.frame` (the run's own head and tunnel). Chromium is driven through DevTools (`agent_runner.shot.Tab`) so
the width is exact and the page gets real time; a probe opens the chat, waits for FD.drawn, and returns the last rows'
positions, the dock's and its chips' tops; then a screenshot. `python3 tests/_session_shot.py 390 /tmp/x.png` runs it by hand.

`tests/test_web_session_shot.py` runs it at 390 and 1280 and checks the end line stands above the chips.

Tried and failed: plain `--dump-dom`/`--screenshot` with `--virtual-time-budget`: headless windows are at least 500 wide,
and the screenshot run came before the socket drew. sh echoed the frame's activity mark (ESC]7717;active) as the last line:
`stty -echo` fixes it.

Finding: with the scripted turn-end screen, B1244 does not reproduce (end line at 603-625, chips at 655 at 390). Noted on B1244.

**Not verified**: a real agent CLI session (Claude Code) through the harness: only a scripted one; the run's real
`attach` path (C26) is not in the chain.
