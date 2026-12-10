# F740 leave plan/ out of task worktrees (sparse-checkout)

Checked the brief's condition ("once plan tools stop reading it there"): it still does not hold, so nothing was changed.

- `done` (agent_runner/done.py ~340-405) ticks/blocks the task with `plan.tick`/`plan.block` on the worktree's
  plan/TODO.md and DONE.md and commits them on task/<ID>; `keep_plan` (B999a) compares them with HEAD.
- slot_prep.checkout (B999c) resets the worktree's plan/TODO.md and DONE.md to HEAD on every slot start.
- `plan brief` falls back to reading plan/ in the worktree (F701's journal).
Only an external plan (`plan_external`) already keeps the plan out of the worktree, with tick markers
(`plansync.ticks`) applied after the merge. Dropping plan/ from in-repo worktrees means moving in-repo plans to
that same tick-after-merge path first: a redesign of how `done` records a tick, bigger than this task.

**Not verified**: none (no code change; the reading of done.py/slot_prep.py is the finding).
