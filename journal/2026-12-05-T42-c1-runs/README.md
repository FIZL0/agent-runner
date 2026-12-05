# T42: make `c1 runs` robust

Cause: the test checked `control_live` right after `subprocess.Popen`. Until the child exec's, its
/proc/<pid>/cmdline is the parent's argv (`tests/test_runner.py`), which holds neither the sid nor
`control`, so under load `control_live` returned 0. Fix: the child prints a line once running and the
test reads it before checking. Same fix for the B59 block's three children (same race).

Ran tests/test_runner.py alone: passes.

**Not verified**: could not reproduce the failure under load on purpose (fork/exec timing); the fix removes the window by construction.

Also: the gate failed on main's pause_hold.py (B1001) in the POSIX scan; guarded os.killpg with os.name.
