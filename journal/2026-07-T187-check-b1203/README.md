# T187: check B1203 on iFizBox

Ran `agent-runner needs` on iFizBox (ssh omarchy-desktop): runner 0.136.0, R144 (lumen merge health) still listed, plus c81 runner-meta question.
B1203 is merged on main but not in any tag yet (version still 0.136.0), so the upgrade the check needs has not happened. Waiting on version 0.137.0.

## Reopened (0.137.0 out)

- The iFizBox run auto-restarted on 0.137.0 (run.log 01:05), yet R144 stayed. Its log said:
  `merge health: drop old question: [Errno 2] No such file or directory: '…/iFizBox/plan/TODO.md'`.
- Cause: `drop_old_item` / `open_item` read `<root>/plan/TODO.md` and called `<root>/run`; iFizBox keeps its
  plan in its own repo (`[plan] repo`) and, as an installed run, has no `./run`. B1203's fix could never fire there.
- Fix: with no root given, read `C.todo` and call `runner_cmd()`. Tests (root given) unchanged and pass.
- Live check: copied the branch's package to /tmp on omarchy-desktop, ran `state.init(); drop_old_item()` in
  ~/repos/iFizBox: "dropped the old question R144"; `agent-runner needs` there now lists 21 items, no R144. Removed /tmp copy.
- Also ran `uv tool upgrade agent-runner` there (0.136.0 → 0.137.0; the run had already restarted on it).

**Not verified**: the fix running by itself from the run loop after a release with it (needs the next release); a
unit test for the `C.todo` path (the live run on the real external plan covered it).
