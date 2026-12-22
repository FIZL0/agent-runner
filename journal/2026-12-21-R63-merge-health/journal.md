# R63/R64 merge health
Cause (run.log, fixer.log): most repairs are retries of one merge: "repair N of 4 did not fix it (committed nothing)". Gate failures: 96 "Automatic merge failed" (conflicts), 19 test_control, others flaky tests. Repair sessions ended with prose ("likely flaky, rerun") not a `FLAKE:` last line, so each merge burns 4 repairs.
Filed B1204 (merge_queue.py) for it. openmx-mods (R64) not checkable here: its run.log is on another host; same counting applies.
**Not verified**: R64's openmx-mods log, not on this machine.
