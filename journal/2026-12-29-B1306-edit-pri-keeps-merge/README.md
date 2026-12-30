# B1306: `plan edit --pri` on a finished task deleted its branch unmerged

Cause: `plan` turned every `edit ID <anything>` into a `change`; with no slot to tell (task waiting to
merge) it fell back to the B19 halt, and `_finish` discarded task/<ID>.

Fix:
- plan.py: `edit_changes_text`; a field-only edit (pri, after, model, size, files, tags) still tells a running
  slot, but never halts when there is none to tell.
- loop_requests.py `unmerged_halt` (called from loop.py `_finish`): a changed finished task keeps its commits
  on wip/<ID> (keep_work); only a drop discards.

Reproduced (on main, new tests copied into a main worktree):
- test_plan `test_edit_fields_never_halt`: FAIL "no field-only edit halts the merging task" got 6 halts, want [].
- test_loop_requests: AttributeError (no unmerged_halt; main discards the branch).
After the fix both suites pass.

Not done: "--pri moves its merge queue entry": merges have no priority order today (they go in finish
order), so there is no entry to move; filed as a follow-up.

**Not verified**: a live run with a real merging task (covered by the unit tests with stubs only).
