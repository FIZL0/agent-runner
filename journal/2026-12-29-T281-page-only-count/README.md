# T281: count page-only processes after a full gate

The check B1308 skipped: after a full gate, are run page servers (page-only processes) left behind?

- A read-only script walked /proc and counted processes whose argv holds `page-only` (not `stop`), with their cwd.
- Before the gate: 0. Ran the whole gate (`tests/test_*.py`, 490 suites, none failed) on this worktree (main a122ac81d + B1308).
- After the gate: 0. B1308's fix holds; no code change needed.

**Not verified**: other slots' gates running at the same time could have started and ended page-only processes too; the
count is a machine-wide snapshot, so a leftover from any of them would have shown, and none did.
