# B1316: main fails the gate on its own (tests/test_device_page.py)

## What failed
The merge gate log (.runner/merge-gate.log) showed tests/test_device_page.py failing: "rig did not stop; try again",
"its whole group is gone" with two pids left, then a cascade (later starts say "running already").
Reproduced here on main's code (and on 04a4b9af7, older): 7-14 FAILs per run, varying.

## Cause
B1314 (Dec 29) made every slot shim and merge gate a child subreaper. A web page command's processes that outlive
their parent are now given to that subreaper, which collects them only every 60 s (shim) or at the end (gate).
Until then they are zombies, still in their process group, so `os.killpg(pgid, 0)` succeeds: device_page._group
said the group was alive, the keeper never ended, and `stop` reported "did not stop".

## Fix
device_page._group: a group with only ended (zombie) processes counts as gone (reads /proc on Linux).
Test: new test_zombie_group, and the suite now makes itself a subreaper (reaper.adopt()) so it runs as it does in a
gate on every machine; the test's own ps-based group() helper skips zombies too.

Before (main's code, new test copied in): `FAIL the group reads as gone / got True`, 21 FAILs total.
After: tests/test_device_page.py passes, twice in a row.

## B1250
B1250 fixed test_audit (an until-watch thread holding MERGE); a different suite. Its check could not see this one:
the device page failure came with B1314, after B1250 landed.

## Not verified
- CI on ubuntu ("Failing: unrelated" in the task line): the CI log was not available here; the local gate is the check.
