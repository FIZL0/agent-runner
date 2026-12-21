# T173: run F816a's skipped check (real conflict, moving main)

Did: added `test_real_git` to tests/test_sched_main_moves.py: a temp git repo, a real `git merge` conflict whose
own CONFLICT line is the park reason, `sched.auto_retry` reading main's head with real `git rev-parse`, then a real
commit moving main. Result: the first look waits a turn, main still -> asked about; main moved -> restarted once,
not twice. F816a behaves as specified; no change to sched.py needed.

**Not verified**: a whole live run (runner loop, real sessions, merge path writing the ledger reason). The ledger
and park count are stubbed; starting a full run with agent sessions just to force a conflict costs real sessions
and would disturb this repo's live run.
