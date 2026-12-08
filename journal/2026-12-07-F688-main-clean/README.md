# F688 daily clean-up of the main checkout

- New module agent_runner/main_clean.py: `[run] main_clean` ("auto" default, a command, or false). The run loop calls `main_clean_tick` each pass; it starts the command in a background thread when a day has passed since the last (kept in notes/main_clean.json, so restarts do not repeat it) or an hour when free disk is under min_free_gb. It takes the merge lock without waiting, so it never runs during a merge, and logs what it freed or how it failed; nothing it does stops the run.
- "auto": tools/context_prune.py (`--delete`, then `--empty` for its trash), tools/main_clean.py or tools/main_clean.sh, else nothing.
- Settings words, a config_settings type hint (false allowed), docs/REFERENCE.md disk section and runner.toml list.
- vitals.py was on the line but not needed: the run loop is where it runs.
- Part of the REFERENCE.md lines landed in an F665 commit (combined session, same file).

**Not verified**: a real run against opentennis on ryha (the command and its trash emptying run only through the unit test with a fake command here); `since` showing the line (it is in run.log, not as an event kind).
Next: none

Review fixes: the tick moved from `fill` (skipped when the API is down or slots are full) to the loop's every pass (held only by a pause); the log line is an event (`main_clean`) so `since` shows it (status.py); opentennis's context_prune.py does take `--empty` (checked in its source).

Attempt 2 (2026-12-08): taken over from wip/F688 by cherry-pick (that merge failed on tests outside this change). Its code landed inside this session's F665 commits (a `commit -a` swept loop.py, status.py, tests/test_disk.py in); this F688 commit holds the tick and journal only. Settings: `run.main_clean` placed in Upkeep with a hint after F681's regroup. tests/test_disk.py and the full gate pass.
