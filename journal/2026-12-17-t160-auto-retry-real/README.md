# T160: run F815's skipped check (a failing merge retrying by itself)

Did: added `test_auto_retry_real` to tests/test_sched.py. Unlike F815's test it stubs nothing: real
wip/T3, wip/T3-2, wip/T3-3 branches in a temp repo, real ledger "not merged, parked as" lines, the real
`parked_attempts`, `auto_retry`, `auto_retry_line` and `block_parked`. Result: retried by itself after the
1st and 2nd park with the newest failure in the brief, not twice per park, and after the 3rd a DECIDE block
committed to the plan; the counted attempts are then cleared. All pass.

Found: test_agent_held (B764c) in the same suite starts a real merge health check that tries `plan add`
on the real plan; filed B1178.

**Not verified**: a whole live `./run` with a real agent session whose merge fails: it needs agent
sessions spending usage and hours of idle wait; the test covers the same functions on real git state,
but not loop.py's call site under a live loop (covered by F815's test_runner changes).
