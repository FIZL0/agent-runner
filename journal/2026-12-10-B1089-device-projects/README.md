# B1089: another device's projects could not be picked

Cause: with another device open under Devices, the drawer drew its projects as plain `<div>` rows (B1052) with no link,
and Home's `/dev/ID/projects` proxy never told the page where that device's Home is.

Reproduced: tests/test_device_projects.py failed on main's code (no links; proxy answer had no home/t).
Fix: the proxy adds `home` and `t` (the peer's base and token) to a peer's /projects answer; 052-device.js keeps them in DS;
050-home.js draws each row as a link to projectLink(home,key,t). The same test passes after.

Note: test_web_home.py's test_login_banner_f126a raised AttributeError (C.run on None config) in my worktree run; it is
in login code this task does not touch.

**Not verified**
- A real second machine: none on this box; checked with a stubbed peer in the test.
- Gate failed on main's code too: watch_usage bound state.C (None) at import (C93 split); fixed to read state.C at call time.
- First watch_usage fix gave no login line with no config loaded (test_watch); now None config checks the default agent as before C93.
