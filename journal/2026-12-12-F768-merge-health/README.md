# F768 merge health watcher

- New `agent_runner/merge_health.py`: parses each run.log (`=== <time> <msg>`), last 24 h: finished→landed (median, worst),
  gates (count, most at once, minutes), missed tests (a test failing on main after a picked gate let a merge through:
  "already fail without it" and similar), flakes, repairs, evictions, entries waiting > 1 h, run stopped/crashed.
  Findings each carry a recommended change and the plan-add args its option queues.
- Runs found: local */.runner under ~/repos and ~; each ssh host in the hosts list is scanned first (hosts.scan, F770),
  then every run.log read over one ssh call (tail 20000 lines).
- Every `[run] health_every` (default 6h, read with a default like gates_max; config.py untouched) from the loop
  (one line in loop.py next to hosts_scan_tick); machine-wide stamp so many runs here check once.
- Report published as page id `merge-health`; Needs you = an R task blocked on a DECIDE whose options are stored as
  option tasks; no new item while the last one is open.
- Live: `python3 -m agent_runner.merge_health --dry report.html` read 9 active runs here and on ryha (12 projects there);
  report.html in this folder. First attempt counted "merged, blocked", "no commits" and restarts as waiting; fixed.
- Mistake: one edit went through a python heredoc instead of the edit tool.

**Not verified**: the full tick inside a live run (filing the real Needs you item and publishing to claude.ai) — doing it
from a worktree would file a task into the plan from a slot; covered by the fixture test with stubs.
Option tasks for runs of other projects are queued in this run's own plan (their text names the run).
