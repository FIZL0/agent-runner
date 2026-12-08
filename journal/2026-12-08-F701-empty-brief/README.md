# F701 refuse a session with an empty brief
- brief.py: `brief_missing(prompt, tid)` spots the "plan brief … produced nothing" fallback.
- slots.start: a task whose prompt has no brief is not started (logged, `not_started` cleanup).
- Sparse-checkout of plan/: not done; tests and tools (plan brief fallback, B999c plan restore in slot_prep) still read plan/ inside worktrees, which the brief's "once no test or tool needs it" condition excludes.
**Not verified**: a live run picking a task with no plan line (covered only by the unit check on brief_missing).
