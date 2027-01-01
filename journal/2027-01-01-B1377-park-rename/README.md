# B1377: the park rename after a failed re-check

## Cause
Both live cases (F890h 01:11, B1370 01:40) happened while B1296a's repair loop ran every ~2 s beside them.
`git branch -M task/X wip/X` moves the ref, then rewrites the branch's section in .git/config; when another
git holds .git/config.lock it prints `error: could not lock config file .git/config / fatal: branch is renamed,
but update of config-file failed` and exits 128 with the rename already done. `_finish` read rc != 0 as failure
and logged LEFT FOR A HUMAN. Today only wip/F890h exists (no task/F890h), consistent with this.

## Before (main's check, reproduced by hand in a temp repo)
```
$ git branch task/W; touch .git/config.lock; git branch -M task/W wip/W; echo rc=$?
error: could not lock config file .git/config
fatal: branch is renamed, but update of config-file failed
rc=128
```
main's `_finish` does `if git('branch','-M',...).returncode:` → LEFT FOR A HUMAN: this check fails on main.

## Fix
`loop.park_branch`: the refs decide (wip there, task/ gone = parked); a rename that truly did not happen is
retried with update-ref only (no config write); a real failure returns git's stderr, now in the log line.

## After
tests/test_merge_recheck.py: with .git/config.lock held, park_branch parks it (ok); plain rename ok; a real
failure carries git's error.

## Not verified
- A live run hitting the lock race again: timing-dependent, cannot be forced in the real run here.
