# B1167 session attach ttyds leak

Before (main, on this desktop): `ps` shows 64 `ttyd -W` processes; c225 has 3 under one parent and 2 more
reparented to systemd --user (pid 3056), c261 x4, c256 x3 — orphans of run pages that restarted. Cause: ttyd starts
in its own session (start_new_session), so a run page that ends without `Terminals.close` leaves it, and the next
page only knew its own `procs`. The new test in tests/test_session_frame.py fails on main (no end_kept_ttyd).

Fix: session_frame.keep_ttyd records each started ttyd's pid (temp dir, file per address+session); before starting
one, Terminals.ttyd calls end_kept_ttyd, which ends the kept pid only when its command line still names the exact
`-b /t/TOKEN/NAME` (so a reused pid or c225 vs c22 is safe). After: test passes.

**Not verified**: the live desktop's existing orphans are not ended until each session's attach starts again
(they predate the pid files); Windows/macOS have no /proc, so there the kept ttyd is not ended (left alone, safe).
