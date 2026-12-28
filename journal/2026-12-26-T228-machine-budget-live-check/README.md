# T228: check F859's machine build budget on a real loaded machine

Looked at this desktop at 03:16, load 424 on 32 cores, many slots running.

- /proc/pressure/io: some avg60 = 78%, memory 0%. `pressed(40)` says "io pressure 78% … (limit 40%)": the hold
  reads the real kernel files correctly and would hold new starts here.
- The shared folder (~/.cache/agent-runner/machine-budget) held 72 notes, all from test suites' temp projects
  (/tmp/agent-runner-test-*), every one dead or stale; `live_counts()` returned {} and `jobs()` gave 32.
- No note from the real agent-runner run: the live run loop most likely still runs code from before F859 landed
  (00:58) and was not restarted, so the share of cores across real runs could not be seen live.

Fixed: `live_counts` now removes notes whose run is gone or stale, so the folder no longer grows for ever (test added).

Found, not fixed (outside this task's files): other suites' loop tests write notes into the real cache folder;
while such a test runs, a real run counts it as another run with live work. Filed as a follow-up.

**Not verified**: cores shared between two real live runs (needs the run loops restarted on code with F859, which
this session must not do); memory pressure holding (memory pressure was 0 at the time).
