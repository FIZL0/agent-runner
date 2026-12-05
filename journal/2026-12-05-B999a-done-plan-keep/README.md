# B999a: done keeps tasks a stale TODO.md lost

Next: B999b (the same guard at merge time) and B999c (why the slot's TODO.md was stale).

- Reproduced first: tests/test_done_plan_keep.py's end-to-end check (a slot worktree whose TODO.md lacks V6,
  `run done G2 --no-test`) failed on the unchanged code: "V6 and its lines are still in the committed TODO.md".
- Fix in done.py: `kept_back` (pure: HEAD's top-level ids missing from staged TODO.md and DONE.md come back with
  their indented lines, before the next HEAD task still there) and `keep_plan` (after `git add`, before the commit;
  only when the plan is inside the repo; the task's own id is skipped). The ids are printed.
- After: both checks in the new test pass.
- Tried and failed: nothing.

**Not verified**: an external plan (plan_dir outside the repo) is skipped on purpose; it is not committed by this commit.
