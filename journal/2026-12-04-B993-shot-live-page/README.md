# B993: run shot hangs on a live run page

Result: fixed. reproduced: yes.
Next: none.

## What I did
- Reproduced on main's code: a local server whose page opens `new EventSource("/events")` and holds it open;
  `run shot http://127.0.0.1:8993/` hung, chromium was killed at 120 s (`TimeoutExpired`), no file.
- `shot.py` now drives chromium over its DevTools protocol (a small stdlib WebSocket client, `Tab`):
  start with `--remote-debugging-port=0`, read the port from the profile's DevToolsActivePort, set the width
  (and prefers-color-scheme dark), navigate, wait for readyState complete (20 s at most), then 2.5 s of real
  time, evaluate the overflow script, `Page.captureScreenshot`. One chromium run gives both the picture and the
  overflow (before: two runs, and the overflow ran on a copy of the page).
- `tests/test_shot.py`: new `test_live_stream` serves such a page; passes in ~3 s (it would hang on main).

## Not verified
- Not shot against a real `run` web page here; the test server mimics its open /events stream, which is the cause.
- Chrome brands other than this machine's Chromium 158 not tried.
