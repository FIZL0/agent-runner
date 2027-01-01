# B1370: a task's own draft in the main checkout no longer stalls its merge

Reproduced: tests/test_merge_stale_main.py on main's code (only the new test and stale_main.py present, no
hook in sched.py) failed the way C117 did: `FAIL the draft does not hold the merge`, the checkout kept
`M cfg.py / A cfg_hook.py` staged, and `git merge` refused (before.txt). After the hook it passes (after.txt).

Fix: new agent_runner/stale_main.py; sched.blocked_by_edits calls clear_drafts before its staged/edited check.
When every dirty file (staged, edited or new) is one task/<ID> changes and each is close (difflib ratio >= 0.8)
to the branch's version, the edits go to <notes>/<ID>-stale-staged.patch, are cleared, and it is logged. Any
other dirty file, or a file far from the branch's version, leaves everything alone and holds the merge as before.
Hooked in sched.py rather than merge.py: merge.py is at its line cap and the check lives in blocked_by_edits.

Why F851's check missed it: F851 was about re-sorting a by-hand list; its check never touched a dirty main
checkout, so it could not see this.

Part (1), what wrote the draft: not found in this task; the log shows no runner step staging it. Filed R238.

**Not verified**: the real writer of C117's draft (R238); the full gate runs at done.
