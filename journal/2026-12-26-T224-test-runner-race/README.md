# T224: make tests/test_runner.py robust under load

The gate logs kept no output of B1233's failure, so I ran 4 copies of the suite at once. Two failed the same
check: "but one whose session still runs in an untagged pane is held" (got another copy's pid). T193's parked
gate failed on the same line.

Cause: `test_resume` starts a fake session `python -c ... --resume net`, and `watch.queue_cut_off` looks for a
live `--resume <id>` among **all** processes. Gates of other slots run this suite at the same time, with the
same id `net`, so one copy found the other's process (and the earlier "queued at startup" check could see a
held slot the same way). Fix: the session id is `net-<pid>`, unique to the process. No timeout touched.

After: 4 concurrent copies, all pass.

**Not verified**: the whole gate (the runner runs it at the merge); other rare flakes in this 8600-line suite
that 2 runs of 4 copies did not show.
