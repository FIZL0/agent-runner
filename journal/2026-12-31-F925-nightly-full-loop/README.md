# F925 nightly full test from the run loop
- loop.nightly_full_tick: with [run] merge_test false and a [run] test, starts nightly_full.nightly once per day (in-memory day guard + nightly's own state guard) in a thread on the main checkout; called beside hosts_scan_tick.
- tests/test_nightly_full_loop.py: off with merge_test true or no test, once per day, again next day.
- F907's skipped check: worktree_runner on this repo through a real detached worktree: `test -f` passed, `false` failed, as expected.
**Not verified**: a full-gate night in a live rapid-mode run (would take a real night and the full gate's hour).
