# B1100: flaky 'a shell with colours runs what is typed'

Reproduced: 12 copies of tests/test_tools_terminal.py at once on main's code, 9 failed with the same output as V85's
gate (only the 101 header, nothing after). A debug print showed the socket closed ~10 ms after the upgrade; ttyd's
own log (stderr captured temporarily) showed "WS ... clients: 1" then "WS closed" with no "started process".
Cause: the test sent the auth frame before reading the 101, so it could reach ttyd in the same read as the upgrade
request, and ttyd closed the WebSocket. A browser never does that.

Fix: read up to the end of the 101 headers, then send the auth frame. After: 20 copies at once, 20 passed (twice).
Product code untouched (the stderr capture was reverted).

Seen once under parallel copies: 'opens' failed with "F1 has no worktree here now" in test_places; not this task's
race, seen only when copies run at once, not filed.

**Not verified**: beside a real busy merge gate (used 20 parallel copies instead).
