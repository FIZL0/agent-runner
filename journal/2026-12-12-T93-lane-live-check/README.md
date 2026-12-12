# T93: live run with a lane task

Throwaway repo /tmp/t93/proj: main, lane/beta one commit ahead (adds b.py), plan task F2 `lane: beta`.
`[run] agent` set to a fake agent script that records cwd, branch, HEAD and files, then exits.
`run run once` (main checkout's code, c7110ca37):
- log: "F2: starts on branch lane/beta", slot 1 runs F2
- the session's worktree: branch task/F2, HEAD f97be2e "beta", b.py present: it starts from the lane branch.
- afterwards: "Plan: F2 landed on branch lane/beta".

Failed first: this worktree's base (merge of T91,...,F773,...) crashes `run run` at start:
web_lanes.py imports lane_notice/lanes, renamed by C90a. Filed B1113 (critical).

**Not verified**: a real Claude session (fake agent script instead; the lane start is the runner's
part, not the agent's). Leftover: /home/rycs/runs/proj (slot dirs of the throwaway repo), outside this worktree.
