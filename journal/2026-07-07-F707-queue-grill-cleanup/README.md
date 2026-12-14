# F707: queue the codebase-grill cleanup

Answer: "Yes, queue all my recommendations". Control session 188 (.runner/control188.log) already
queued every recommendation after the answer: C78 (dead code), C79a/b (ui_model exec parts),
C80a/b (web exec parts), C81 (plan shims), C82 (runner globals copy and __setattr__), C83 (config
shim), R29 (small-module merge audit), R30 (scheduled-check watchers audit). Item 8 (vulture false
positives) means do nothing. Checked each id with `run plan <ID>`: all present. Nothing new filed,
to avoid duplicates.

**Not verified**: none.
