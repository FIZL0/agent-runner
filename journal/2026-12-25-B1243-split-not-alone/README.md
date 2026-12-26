# B1243: the file-split task is no longer (alone)

Cause: file_split.queue_file_split filed the split task with `alone_=True`, so it waited for the whole merge queue and held every other task.
Why B990's check missed it: B990 tested a CONFIRM with a dir/** glob not holding a B task in tests/test_sched.py; it never looked at the (alone) tag file_split.py puts on the split task, which is what held the 17 tasks.

Before (main code, new checks in tests/test_file_split.py): FAIL "critical, not alone (B1243)", FAIL "the run does not read it as alone", and pick() with C1 running returned None (TypeError) instead of the task on src/b.py.
After: dropped `alone_=True`; all checks passed.

Note: a `git checkout` of file_split.py during the before-check reverted the fix once; re-applied.

**Not verified**: the full gate is run by `done`; a live run with a real split task was not watched.
