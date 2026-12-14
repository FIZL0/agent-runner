# B1155 demo --remove takes the run's gate and repair worktrees too

Before (main code, test_demo with a gates/gate1 and a repair worktree added under the runs home):
`FAIL nor with a take of a task`, `FAIL it is removed`, `FAIL with the run's worktrees of it` — remove refused gate1 as "not a run's own".

Fix: demo.remove counts `<home>/gates/gateN` and `<home>/repair` as a run's own, and removes the emptied `gates` folder so the runs home folder goes too.
After: test_demo passes in full.

**Not verified**: none.
