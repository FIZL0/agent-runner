# T130: live demo run, a task failing its real gate, then Retry on the run page

Result: **the check passes.** In a fresh demo project (`run demo`), with a stand-in agent (`fake_agent.py` here:
F4's first attempt commits a failing unittest; once its brief holds the `plan retry` note it commits passing code),
`slots = 1`, `repair_merges = false`:

1. F4 finished, its real merge gate (`python3 -m unittest`) failed, it was parked as wip/F4.
2. `status` showed "tried this run, still open: F4: merge: its gate failed: FAILED (failures=1)", the next step and
   the `plan retry F4` command. The run page (Work, 390 px, `demo2-before.png`) showed "Stopped this run: …",
   "Next: retry from wip/F4 and fix what stopped it" and a Retry button.
3. Pressing Retry in headless chromium (`run shot --click`) showed "F4 is queued again" (`demo2-after.png`), wrote
   the retry note on F4's line, the run put F4 back in the pool, the new session's brief carried the note
   (the fake agent saw "retry: last attempt stopped at"), and F4 merged and was ticked in the same run.

## What went wrong on the way
- Prompt is argv[1] for an interactive session, not `-p`: the first fake agent hung on stdin; fixed.
- The first demo run was started from this slot's shell, so it inherited AGENT_RUNNER_* variables and the page's
  Retry was refused ("this slot works on agent-runner"). A setup artefact; restarted with those variables unset.
- That restart made F4 park a second time, and then Retry did not restart it: the 2-park limit blocked it on a
  person at once. Filed **B1153**. Second demo (`demo2`) done cleanly for the pass above.
- Step reading: "FAILED (failures=1)" read as step "merge", not tests. Filed **B1154**.
- `demo --remove` refused while the run's gates/gate1 and repair worktrees existed; removed them with
  `git worktree remove`, after that both demos went. Filed **B1155**. Empty `gates` folders remain in
  /home/rycs/runs/demo-t130 and /home/rycs/runs/demo2-t130 (outside this worktree, so left).

## Not verified
- A real Claude session in place of the stand-in agent: not run, to spend no usage; the runner's side (gate, park,
  page, Retry, brief) was all real.
- Desk width (1280) of the row: only 390 px looked at.
