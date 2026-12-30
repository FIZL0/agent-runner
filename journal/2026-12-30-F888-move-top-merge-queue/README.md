# F888 plan move ID top reaches the merge queue

- `merge_run.move_top(tid)`: calls `fix_first([tid])` on this repo's in-process queues; when none holds it (the
  `plan move` CLI runs in its own process), it leaves a mark in `.runner/move-top/<ID>`.
- `merge_run.take_moves(q)`: the queue driver takes those marks each tick and calls `fix_first`.
- `plan.move(..., 'top')` calls `move_top` after writing the plan.
- Test `t_move_top_gates_alone_first`: a queued entry moved top is first, gated alone on main, lands first; the
  CLI mark path is taken by `take_moves`.

Decision: a mark for a task not queued yet stays until it enters the queue (it was asked to go first).

**Not verified**: a live run taking a `plan move` from the CLI end to end (only through the unit test's calls).
