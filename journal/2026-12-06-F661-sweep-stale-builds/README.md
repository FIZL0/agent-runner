# F661 sweep stale build output before each task and merge

- `build_clean.sweep_stale(d)`: in each Cargo profile folder of worktree `d` (found by `build_folders`), deps/ files are grouped by hash and named by artifact (lib prefix stripped for .rlib/.rmeta/.so/.a); hashes older than the newest of their name by over an hour go with their `.fingerprint/*-<hash>` and `build/*-<hash>` folders; in incremental/ each crate-hash keeps its newest `s-*` session (and its lock). Ages are mtimes, never atime.
- Skips a worktree any process has its working folder in (/proc/*/cwd).
- `slots.trim` calls `sweep_logged` first, every time (trim runs before each task and merge); it logs count and GB freed.
- Decision: hashes within 1 h of the newest of a name count as the same build (two versions of one crate, e.g. syn 1 and 2, or host vs target builds), so a live build is not torn down each task.
- slots.py at its 1500-line cap: freed a docstring line to add the call.

**Not verified**: not run against a real opentennis target (no cargo build here worth the time); the fixture test covers the rule.
Next: watch the run log for "swept ... freed" lines on opentennis.
