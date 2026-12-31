# F910 Waste watcher, part 3: tests and tokens spent again

## Measured first: agent-runner on rycs, 2026-12-30 11:00 to 2026-12-31 11:00 (`python3 -m agent_runner.waste_work .runner/run.log --at 2026-12-31T11:00:00 --tokens`)

- landed 144 (each counted once; a landing logs `merged`, `landed on main` and `pushed`: counting all gave 658), rapid 0
- gates 1448: 10.1 per landing. Gate minutes (start line to result line) 10,152, 70.5 per landing. A gate is a start
  line (`the gate tests what changed`, `merged ahead`, `the gate runs once more`, `gated alone on main`) or a result with
  no start seen.
- failed on an entry ahead: 937; **637 within 3 s of the line before (failed at once, before any test ran)**, 300 after
  running tests; deepest stack 44.
- own gate failures 106, killed 36, gates restarted before a result 250, repair sessions that committed nothing 19.
- same suite failing in 3+ gates: tests/test_red_queue.py (7). Tasks repaired/started 3+ times: F888 (4).
- tasks ending with no commits: 8; transcripts of no-commit tasks: 16 sessions, 5.6M tokens (transcripts read by real
  time, last day from now, not exactly the window). No session past 100k context peak (median 22k, 90% 52k, max 108k).
- The brief's ~625 gates for 12:00-11:00: run.log has 596 gate start lines (`tests what changed`, `merged ahead`) in
  that window, which matches. My 1448 also counts each failed-ahead result with no start line (most of the 637 fast
  ones) as a gate, so the per-landing number is high; F926's gate record will give the true count.
- Review fixes: a rerun line no longer counts as a repair; dead regex group removed; the fast/slow split's docstring
  says it compares with the failed-ahead line before.

## What was built

- `agent_runner/waste_work.py`: reads run.log with merge_health.parse, works out the numbers above and findings in
  merge_health's shape (one-tap option + queued task): cap stack depth at gates_max, fix this suite first, rerun a
  failed gate once before a repair, split or stop a task, look into no-commit sessions / large contexts. Changes no
  setting. Context peaks come from run.log's `exited (… context Xk first, Yk peak)` lines.
- `merge_health.check` adds these findings, so they share its report and Needs you item (one small hook, outside the
  task's file list but it is the reuse the brief asked for). waste.py unchanged: not needed.
- Follow-up F926: a real per-gate record (R220's ask), which needs gate_pool.py, not on this task's files.

## Not verified

- Gate minutes are estimates from log line times (no gate record yet: F926).
- Token findings run only from the CLI (`--tokens`): merge_health's check covers runs on other hosts whose transcripts
  are not readable here, so it reads only run.log's context peaks.
