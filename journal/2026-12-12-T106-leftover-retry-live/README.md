# T106: F780's leftover retry, checked in a live run

Redone fresh on today's main as the person asked (the wip/T106-* branches failed to merge on main's then-broken
test_control and on conflicts in plan files). The check itself is a live run, done in the earlier attempt; its
findings are carried here. No code changed.

The live run: `run run 1 --pause 2` on a throwaway demo project (/tmp/t106/proj, `agent-runner demo`) whose
`[run] agent` was a fake script that writes farewell.py and exits without `done`. About 6 minutes, 6 sessions.

What it showed (run.log):
- Session 1 ends uncommitted: saved on wip/F3, "back in the pool (retry 1 of 2)"; the next session starts. Works.
- Session 2 ends uncommitted: saved on leftover/F3, "back in the pool (retry 2 of 2)", and in the same second
  no_commits.py blocks it ("2 runs in a row ended with no commits"). So `retries = 2` gives one retry, and
  leftover_retry's own DECIDE never shows.
- No retry brief carried F780's "start from the saved work" line: the first save is wip/<ID>, and `brief_line`
  only looks at leftover/<ID>.
- The run did not go idle silently: each task ended blocked under Needs you.

Both bugs are filed as B1117 (still open).

**Not verified**: the live run was not repeated on today's main (the findings are from the earlier attempt; B1117,
which would change the behaviour, has not landed). A real Claude session was not used (a fake agent stood in; the
runner's side is the same). The run page's look of these items was not checked.
