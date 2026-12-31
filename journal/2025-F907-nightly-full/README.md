# F907 nightly full test

Added agent_runner/nightly_full.py: once per day runs the [run] test on main (detached worktree);
green records main as last green; red bisects first-parent commits since last green and files a
critical B task naming the first failing merge. Test: tests/test_nightly_full.py (temp git repo).

Hooking it into the run loop needs loop.py, outside this task's files: filed F925.

**Not verified**: a real run of the worktree runner on this repo's full gate (hours); only the
injected test runner is exercised.
