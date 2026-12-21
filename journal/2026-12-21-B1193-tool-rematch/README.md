# B1193: a [run.tools] entry added later picks up CONFIRMs and by-hand checks

Why obvious: on main, `git grep "by_tool(" main -- agent_runner` shows the one call at `outcome.keep_by_hand`
(a task's end); `settle_hand` skips settled items and no code reads CONFIRM asks against `[run.tools]`. So a tool
configured after T59/F59 ended can never match them: nothing re-runs the match. Before the fix
`tests/test_tool_rematch.py` fails on main (ImportError: no `agent_runner.tool_rematch`); after it, all checks pass.

Did:
- `agent_runner/tool_rematch.py`: digest per tool entry in `<notes>/tool-rematch.json`; `tool_for` over all tools,
  acting only on a new/changed entry (label -> name); edges: tried, PERSON_ONLY, matched tool itself forbidden.
  CONFIRMs reopen with `needs:` + note (via `land.reopen_for_tool`, committed like `reopen_until`); by-hand checks
  queued as T with `--needs`, removed from the list once queued. Digest saved only for tools whose matches all went.
- `until_watch.tick` runs one round before the until checks.
- REFERENCE: "A tool added later" under Shared tools.

**Not verified**: `land.reopen_for_tool`'s commit path in a real run (test injects the reopen; it mirrors
`_reopen_until`, which test_until_watch covers). Not replayed on lumen's real plan (another project's runner).
