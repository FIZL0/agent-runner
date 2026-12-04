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
- Review fixes: the load wait now waits for the new page (not about:blank) and survives an eval during
  navigation, a page that does not load in 20 s is an error, the overflow parse is exact, a stale output file
  is removed first.
- Real run page (B987's serve_goals.py, a run page on a temp project): main's code hung 120 s
  (`TimeoutExpired`, no file); this branch: 2.9 s, `live-390.png`, overflow none.

## Not verified
- Chrome brands other than this machine's Chromium 158 not tried.
