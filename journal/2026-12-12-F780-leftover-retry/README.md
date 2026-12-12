# F780: retry a task whose session left work uncommitted (issue #12)

- New `agent_runner/leftover_retry.py`: when `save_leftovers` saved a branch (leftover/<ID> or wip/<ID>), the task is
  not added to the run's tried set, up to `[run] retries` (default 2) times, counted in `.runner/.../leftover-retries.json`.
  After the last, `tick` (from `loop_after`) blocks it with a DECIDE under Needs you naming the saved branch.
- Brief (`brief.py`): when leftover/<ID> branches exist, the brief names the newest and says to start from it.
- `status` already says "tried this run" for tasks in the run's tried set (B968), so no change was needed there.
- Test: tests/test_leftover_retry.py; ran test_no_commits_loop, test_config, test_brief: pass.

Note: a wip/<ID> save (no commits) also counts toward no_commits' own block after 2 runs (B774); that block still goes
under Needs you, so the run does not idle silently either way.

**Not verified**: the whole loop path (`_finish` → no tried add) in a live run; covered only by the unit test of
`again` and reading the code.
