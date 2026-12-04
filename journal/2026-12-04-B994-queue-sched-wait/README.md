# B994: Work tab shows the scheduler's own wait reason

Next: none.

- Reproduced: tests/test_ui_model_queue_wait.py run against an export of main (`git archive main`) fails
  "the wait line on the held row" and "the Work tab shows it": B2, held back by b.py that taken task B1 touched
  beyond its line, read "Ready to start when a slot is free". On this branch it passes.
- Fix: `queue_rows` adds `sched_wait` to ready/critical rows from `sched_wait_words()`, which reads the
  scheduler's dry run (`status._start_why` -> `sched.explain`) and keeps the file/sibling/alone/ordered waits.
  `planWords` shows it before the B974 page-side guess.
- The test builds the dry run's entry with the real `sched.clash`/`clash_why` on a busy tuple holding a touched
  file (as `held()` builds it for a taken task); it mocks `status._start_why`, not git.

**Not verified**: the full `sched.explain` path with a real `take` and real touched files (git worktree setup)
is not run end to end; the cost of the dry run per snapshot was not measured (it is only read when a ready row exists).
