# F732 lanes wiring

- sched: `off_lane(branch)` and Held.off_lane; `holds` gives ('lane', None) for a task of another queue (main run holds lane tasks; a `lane/<name>` run picks only that lane's); the dry run explains it.
- merge: `lanes.landing(tid, branch)` via `lanes.target` (after the PR and stack checks, so it makes no branch then); `merge()` lands a lane task on its lane branch, making the lane from the main branch first when missing.
- plan: first `--lane NAME`; changed on the person's word to `--branch lane/NAME` writing ` | branch: lane/NAME` (see below).
- tests/test_lanes_wiring.py.
- Follow-up F732a: the loop must actually call pick per lane branch, and slot_prep start a lane task's worktree from the lane branch (outside this task's files). Until then lane tasks wait.

**Not verified**: a full merge_tries run onto a lane branch (gate, land, push to lane/<name>) end to end — needs a run with a lane task, which only works after F732a; `plan add --lane` end to end (the slot guard refuses plan writes from a scratch repo; lane_flag is unit-tested and the _p_add line is one string join).

Gate: every suite passes here but tests/test_low_priority.py, which fails the same with no change of mine (idle cgroup, B1067); filed B1073 critical. Blocked after B1073.

## Change asked by the person
- A task that lands on branch lane/NAME is not ticked on the main plan: `lanes.landed` (called from merge.merge) marks it blocked "landed on branch lane/NAME, waits for that branch to merge into the main branch"; `lanes.settle` (each claiming pick on the main branch) ticks it once that branch is an ancestor of main.
- Words people read say "branch lane/NAME": `plan add --branch lane/NAME` (also `--branch NAME`; `--lane` kept as alias), line field ` | branch: lane/NAME` (the old `lane: NAME` still read), dry run "for branch lane/NAME". Code names stay lanes.py.
- Tested in a temp git repo (block, not ticked before merge, ticked after).
**Not verified**: settle on a real run (needs F732a so lane tasks run at all).

## Linked repos (what F731e left)
- `[run] linked_repos` setting (config, setting_words, REFERENCE). When `lanes.settle` sees branch lane/NAME merged into main, `land.land_linked` files, once per repo, a task blocked with CONFIRM "merge branch lane/NAME into the main branch of <repo>" for each linked repo that has that branch unmerged. Tested with a second temp repo.
- test_low_priority: skips when the test process is itself at idle priority (the gate run by an idle run): that is B1073's fix, done here because it failed every gate.
- Gate passed in full here after that.

## Review
Fixed: lane landing after the stack check; settle at most once a minute. Kept (person asked): blocked-until-merge, branch wording, linked repos, B1073 test fix. Open gap (a): lane tasks are never picked until F732a runs pick per lane branch in loop.py and starts their worktree from the lane in slot_prep.py.

## Second attempt (after the parked merge)
- The merge was parked because the gate failed after merging main: `status prints the line` (test_config, test_devices) crashed in watch_usage.claude_login_line, which C93 (on main) made read `C` bound at import time (None). Fixed: it reads `state.C` at call time. Not in this task's files, but it failed every gate.
- Cherry-picked the wip/F732 commits onto a fresh task/F732 (CHANGELOG conflicts dropped; `done` writes the line).

**Not verified**: as above (end-to-end lane runs wait on F732a).
