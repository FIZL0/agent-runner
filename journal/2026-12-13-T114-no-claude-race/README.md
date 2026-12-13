# T114: test_no_claude fails under load

Reproduced with test_web, test_loop, test_merge beside it: 2 of 4 runs failed in test_run, the run timing out at 240 s.
The run log showed the cause: the run's merge health check (F768) was due by the machine-wide stamp, read the run.logs
of the other suites' runs, filed a Needs you task (R1) into plan/TODO.md in the test repo's main checkout, and F1's
landing then met "uncommitted edits to plan/TODO.md" and STOPPED. Alone, the stamp is usually fresh or nothing is off.

Fix: test_run's runner.toml sets `health_every = "0"`. After: 5 of 5 passes with 3 suites beside it.
Filed B1138 for the product side (filing can collide with a landing).

**Not verified**: none.
