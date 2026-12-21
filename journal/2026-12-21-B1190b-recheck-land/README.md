# B1190b: run rechecks in until_watch's rounds

- Added `until_watch.recheck_round`: runs `recheck.round_` on the main checkout's plan, collecting the passed tasks, then `land.reopen_recheck` reopens them (P.unblock with the note), commits TODO.md holding MERGE (skips with uncommitted edits / plan pull when shared), logs and notes what passed. `tick` runs it each round.
- Reproduced (obvious): on main nothing called `recheck.round_` from the run at all (grep shows no caller outside tests), so a passing recheck never reopened anything; tests/test_recheck_land.py fails on main (`until_watch` has no `recheck_round`, `land` no `reopen_recheck`) and passes now.
- First try failed: `P.asks(None)` reads the cwd's plan, not the run's; now passes `S.ROOT / plan_rel('TODO.md')`.

**Not verified**: a live run reopening a real task by recheck (covered only by the temp-repo test).
