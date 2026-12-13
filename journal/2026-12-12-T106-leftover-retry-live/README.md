# T106: F780's leftover retry, checked in a live run

Ran a real run (`run run 1 --pause 2`) on a throwaway demo project (/tmp/t106/proj, `agent-runner demo`) whose
`[run] agent` was a fake script that writes farewell.py and exits without `done`. About 6 minutes, 6 sessions.

What the live run showed (run.log):
- Session 1 ends uncommitted: saved on wip/F3, "back in the pool (retry 1 of 2)"; the next session starts. Works.
- Session 2 ends uncommitted: saved on leftover/F3, "back in the pool (retry 2 of 2)", and in the same second
  no_commits.py blocks it: "LEFT FOR A HUMAN — 2 runs in a row ended with no commits". So `retries = 2` gives one
  retry, the log's "retry 2 of 2" is wrong, and leftover_retry's own DECIDE ("Finish F3 from its saved work") never
  shows; the person gets no_commits' DECIDE instead, which does not name the saved branch.
- No retry brief carried F780's "An earlier session ... start from it" line: the first save is wip/<ID>, and
  `brief_line` only looks at leftover/<ID>. (The older "An earlier attempt ... is on wip/T1" line was there.)
- The run did not go idle silently: each task ended blocked under Needs you, and the run then went idle.

Filed B1117 for both bugs. No code changed here.

**Not verified**: a real Claude session (a fake agent stood in; the runner's side is the same). The run page's look
of these items was not checked.

Redo: landed fresh on main (wip branches failed merges on conflicts and a broken main test); the live check results above are from the earlier attempt, not re-run.
