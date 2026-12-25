# F838: go with the recommended answer after a wait

- Extended F834's `auto_decide`: the wait is now `[run] decide_default_after` (hours, default 48, 0 = off) and any
  recommended answer is taken (builds too), except when the task is a release (V) or the question/answer names
  releases, money, secrets, deletes, a tool/device or a login (`STAYS` regex).
- `since` shows "went with the recommendation on <title>: <answer> (undo: plan undo-taken ID)" from a new event
  `decided by default`, logged once per take.
- New `same_asks.py`: Needs you (`status.waiting_ok`) folds DECIDE/CONFIRM items whose questions match (case,
  punctuation, answer bracket off) into the first, "(also asked by D3)"; `plan._answer` reopens the twins with the
  same answer.
- Tests in tests/test_auto_decide.py (T3's build answer is now taken, changed from F834 on purpose).

Decisions: concept pages (CONCEPT label) are not auto-approved: approving a concept queues a build, and its
options live in a page, not a DECIDE bracket; left to the person. The sensitive-word check is a word list, so it
errs toward waiting.

**Not verified**: the live run loop round (until_watch calls `auto_decide.run_round`, unchanged) was not run
against a real project; covered by the unit round only.
