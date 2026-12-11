# T79: a lane task end to end

Built `tests/test_lanes_e2e.py`: a throwaway repo, `R.init`, the scheduler's lane holds, then the real
`merge.merge` of a lane task (gate `true`), then merging lane/beta into main and `lanes.settle`.

Found a real bug: the merge built fine but `land.land` refused with "the main checkout has another branch out
(main, not lane/beta)": a lane task could never land while the main checkout sits on main (always). Fix:
`lanes.move_out` fast-forwards the lane's ref to the tested merge when no worktree has that branch out
('conflict' when the lane moved on, so the caller rebuilds; a why when the branch is out in a worktree).
`land.land` calls it for lane branches only.

Also seen: merging lane/beta into main brought the task's own tick (it was [x] on its branch), so `settle` had
nothing left to tick; the test accepts either.

**Not verified**: a lane task done by a real agent session under `./run` (the session part is replaced by a
hand-made task branch; the scheduler pick is checked by `sched.off_lane`, not by a running loop). A real run would
spend a real agent session; the merge/land path, where the bug was, is real here.
