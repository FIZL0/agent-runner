# T103: live merge health check (fresh redo on main)

- Live ticks ran every 6h (run.log 2026-12-13 00:27, 06:27, 12:27): 2-5 runs checked, things off found, report at
  /concept/merge-health. A real Needs you item exists: R33 (Merge health DECIDE with option buttons), still open.
- Bug found: the stamp (~/.config/agent-runner/merge_health.json) holds `item: ""`, so each tick tries to file a
  twin of R33; `plan add` refuses it and the tick says nothing. Fixed with `open_item()`: an open Merge health item
  in the plan is adopted before filing. Test added; test_merge_health passes.
- Did not reuse the wip branches (their parks were merge conflicts); re-applied only the code diff.
- omarchy-desktop ssh timed out in the live ticks (host unreachable then); the local runs were still checked.

**Not verified**: publishing to claude.ai: every live tick logs "no claude.ai page without Claude Code" (the feed
model runs on the harness here), so the report falls back to the run page copy by design.
