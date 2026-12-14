# B1146: a task blocked on a device waits on it, not under Needs you

Cause: `done --blocked "BLOCKED: Plug the iPhone 15 Pro into USB and unlock it"` starts with what a person does, so
B810's machine-wait refusal let it through as a person's block, with no `--until`: nothing watched the device, and
it stayed under Needs you until someone answered by hand.

Why B1087's check missed it: B1087 was a different bug (merges held for a restart deadlocking); its check covered
merges, never a block on a device, so nothing tested this path. The report names it only as the last bug in the area.

Fix: `agent_runner/device_wait.py`: `done` reads a `BLOCKED:` line given with no `--until`/`--after`; when it
names a shared tool of the project (its name, label, or description's lead, e.g. "iPhone 15 Pro"), it sets
`--until tool:NAME`. The until watch then runs the tool's check (the one `wait-for` uses) each round and reopens
every task waiting on it once it says free. DECIDE/CONFIRM lines are left alone.

## Check (tests/test_device_wait.py)
Before (fill_until made a no-op, i.e. main's behaviour), failing on main:
```
  FAIL B637 is not under Needs you   (and T140, F574)
  FAIL all three reopen with no person action   got []
  FAIL queued again; the login one waits on   got ['~', '~', '~', '~']
5 FAILED
```
After: all checks passed (three tasks leave Needs you, all reopen once the fake probe file exists; a login block stays).

## Not verified
- Tasks already blocked under Needs you before this lands (B637, T140, F574 in iFizBox) are not converted; a person
  answers those once, or they are reblocked. Not checked on iFizBox's real runner (other machine/project).

Second attempt: the first (wip/B1146) failed only on a merge conflict in plan/CHANGELOG; cherry-picked its code commit onto fresh main cleanly, suites test_device_wait and test_done pass.
