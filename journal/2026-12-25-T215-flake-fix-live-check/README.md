# T215: live check of F853 (flake fix task via real plan add)

Cloned the worktree to /tmp/t215-live, recorded 4 flakes of tests/test_x.py, ran
`queue_fixes` with the real `plan_hooks` (real `./run plan add`).

- First try filed nothing: inside an agent slot, `run plan add` refuses from a
  directory that is not the slot's worktree (exit 3). Not a product bug: the runner
  calls it from the main checkout with no slot env. Reran with the slot env unset.
- Result: `T216` filed once (plan commit, git status clean, run log line printed);
  a 5th flake queued nothing while T216 is open.

No code change.

**Not verified**: the call from inside a real merge-health pass on the live runner
(needs real flakes to happen); the scratch clone /tmp/t215-live is left (outside the worktree, not deleted per the rules).
