# F851 Re-sort the saved 'Try these by hand' list once

- Added `outcome_triage.resort` + `needs_hands`, called at the start of `settle_hand`: once per rule (marker `resorted: F846` in the list file), each landed task's check that needs no hands on a real device (device heading Anywhere, no HANDS/PERSON words, or reachable) is queued as a low T task after the task and leaves the list.
- Each project's own runner does this on upgrade (settle_backlog already only settles its own project).
- Test: tests/test_outcome_resort.py (anywhere + iPhone items; only iPhone stays; runs once). Other outcome suites pass.

**Not verified**: the real lists in the 10 projects on omarchy-desktop; they re-sort when each project's runner upgrades.
