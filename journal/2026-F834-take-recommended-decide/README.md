# F834: take a recommended DECIDE after 3 days

Did: new `agent_runner/auto_decide.py`. Each until-watch round (`until_watch.tick`) finds DECIDEs asked 3+ days
ago whose one recommended answer only closes or re-queues work (word list: no/drop/skip/keep/later/retry...;
build/ship/delete/plan-it answers wait), reopens the task with "your answer (taken by the runner...): X — undo
with `plan undo-taken ID`" and commits the plan. The why is kept in `.runner/taken-decides.json`;
`plan undo-taken ID` blocks it again with the same DECIDE and first date, and it is never taken again.
Test: tests/test_auto_decide.py.

Split off: F834a (approved concept queues its build at once), F834b (unattended-impossible checks go to the
by-hand list) — not done here, to keep this change small.

**Not verified**: the live commit path (`run_round` in a running loop) — only `round_` is tested on a temp
plan; `run_round` mirrors `land.reopen_recheck`. The word heuristic will miss some safe answers (they just wait).
