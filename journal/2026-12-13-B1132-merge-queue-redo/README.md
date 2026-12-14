# B1132: redo F767f (merge queue view) on main

Earlier attempt wip/B1132 failed to merge (conflict with B1136 in ui_model_queue.py and 076-status.js). Redone: applied wip/B1132's code diff with `git apply --3way` on today's main; resolved the two conflicts by keeping both sides (B1136's stalled_why/stalledHTML and F767f's merge_queue_rows/queueHTML; statusHTML shows stalled card and the Merge queue section).

Before (main): tests/test_ui_merge_queue.py copied into a main worktree fails: `AttributeError: module 'agent_runner.ui_model_queue' has no attribute 'merge_queue_rows'`; the run page has no Merge queue section.

After: test_ui_merge_queue, test_ui_model, test_status pass. Shots via tools/lab.py with `tests/test_ui_merge_queue.py --fixture`, `/?t=lab#status`, dark: s390.png, s1280.png show the Merge queue section; overflow none at both widths.

T110 (live run page check) blocked --after B1132: the code must be on main and the run restarted first.

**Not verified**: the queue on the live run page (T110, after this lands).

Third try (after B1148): wip/B1132-2's merge failed only because its branch carried the plan tick; took just its code, test and journal files onto today's main (applied cleanly), test_ui_merge_queue/ui_model/status/loop pass. Screenshots from the second try kept (same code).
