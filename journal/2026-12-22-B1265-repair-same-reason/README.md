# B1265: repair loop stops at the second same reason, whatever its details

The 'same reason twice' stop (C109) lives in `agent_runner/merge_retry.py`, not merge.py as the task named;
it compared the whole reason string, so two 'left edits uncommitted' reasons whose details differ (log path,
submodule name) did not count as the same, and all 4 repairs ran.

- Before (main): new check in tests/test_merge_retry.py, two 'left edits uncommitted' reasons with different
  details -> `FAIL B1265: the same kind of reason twice stops after the 2nd session` (4 sessions ran).
- Fix: compare the reason's kind (its RETRY prefix). The 'bounded by tries' check now alternates kinds.
- After: test_merge_retry.py and test_merge.py pass.

**Not verified**: the exact partyboard N152/N153 reasons (that repo is not on this machine); the cause assumed is
reasons differing only in details. Submodule edits are already reset each repair by sync_submodules (--force).
