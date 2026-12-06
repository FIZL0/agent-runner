# F660 Trim builds on the footprint page

Did: `build_clean.trim_plan` / `trim_builds` / `trim_folders` (same build_folders rules as clean_builds, minus
the 3-day quiet and run-off conditions); worktrees a slot runs a task in or a process works in are left out, and
each folder is checked again right before it goes. `vitals.footprint` adds `trim` and `trees` (per-worktree
sizes); `/vitals/clean` sends `build:` ids to `trim_builds`. The page gets a "Trim builds <size>…" button using
the same tick list as Clean, and a Worktrees size list under More.

Decision: the per-worktree list sits under the footprint's More, beside Largest folders, to keep the card short.

Test: `test_trim` in tests/test_build_clean.py (one busy, one idle slot with cargo targets).

**Not verified**: the page was not screenshotted against a live Home with real worktrees (no Home with idle
build output reachable from this session); JS passes `node --check` only.

Next: none.
