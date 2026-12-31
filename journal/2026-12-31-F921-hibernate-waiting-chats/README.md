# F921: stop waiting chats' processes after control_idle; cap warm chats (LRU)

Did:
- `control_verdict`: a chat ending on a DECIDE or open question is kept until `control_idle`, then 'close'
  (`control_idle.waiting_why`); before, F706 kept it for ever.
- `control_idle.stop` (the close path, moved out of `close_controls`): a waiting chat's question is filed under
  Needs you first (`file_control_ask`, which reuses an item already asking it); if it cannot be filed now the
  process is kept and the next look tries again. So the question card stays under Needs you; a message resumes the chat (B859).
- Warm cap: `control_idle.WARM_MAX` (6) live control processes; beyond it the least lately active chats that only
  quiet keeps (not renamed, not on a page, no turn or background task running) stop, same path.
- Tests: new cases in tests/test_control_hibernate.py; F706 expectations in test_runner.py and
  test_web_chats_harness.py updated to the new rule.

Decisions: the cap is a constant, not a setting (config.py not in the task's files); it counts this project's
control processes (what one run sees), not every project on the machine.

**Not verified**
- B1287's skipped check (write to an idle-closed chat on the desktop and read 'resumed in X s' in the run log):
  needs a real Claude Code chat and a person on the desktop app; not run here.
- A real chat stopped while waiting, then its Needs you card answered: covered by unit tests with mocks only.
