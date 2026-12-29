# B1293 queued bubble docked on the box

Why B1269's check missed it: B1269 made the bubble opaque, and its check was "nothing behind is readable" through the bubble. But the bubble still floated (absolute, inset by --s3 at the sides, --s2 above the dock) over the session's frame, which kept running down to the dock. Feed lines passed *under* it: the parts beside and between bubbles stayed visible, so lines showed cut in half at its edges. Opacity was never the issue; overlap was.

Repro (before, on main's code): added to `test_queued_bubble` in tests/test_web_chats_harness.py two checks: the band is full width and opaque, and feedPlace counts the queued band's height in the dock. Run on main's page code:
```
2 FAILED:
  - B1293: the queued band is full width and opaque
  - B1293: the session stands above the queued band
```
After the fix: `all checks passed`.

Fix: `.feedqueued` is a full-width band (left/right 0, padding, background --bg) sitting flush on the dock; feedQueued() records its height in `FD.qh` and redoes feedPlace() when it changes; feedPlace adds `FD.qh` to the dock height (frame placement and --feeddock for the stand-in), so the session's last line stands above the band. Rule added in docs/style/session.md.

**Not verified**: no phone-width screenshot of a live working session with a queued message scrolled up; that needs a real busy session in the page, which the static test cannot set up. The geometry check is a code check, not a picture.

## Reopened after B1294 landed
The fix (12113487c) is already on main; reopened only to tick once B1294 landed. Reran tests/test_web_chats_harness.py on current main: `all checks passed` (the two B1293 checks included). No code change in this session.
