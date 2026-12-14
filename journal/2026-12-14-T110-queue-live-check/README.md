# T110 + T129: the merge queue on the live run page

The F767f code is on main now (B1132, C107). Checked on the live run (0.127.0, 6 tasks in the merge queue):

- `run status` lists "merge queue: 6 in order, 6 of 16 gates running" and one line per entry ("1. B1127 …: Gate running 2 min").
- The live run page (https://omarchy-corsairai.beetal-ling.ts.net:8771/p/agent-runner/, Running now) shows a "Merge queue" section in place of Finishing up: "6 in order · 6 of 16 gates running", rows numbered 1-6 with task chip, title and "Gate running N min" with a live dot. Shot with `run shot --click '[data-view="status"]' --wait '[data-k="mqueue"]'` at 1280 and 390 wide; no sideways overflow.

No code change. The wip/T110 branch held only an old journal; nothing to bring over.

**Not verified**
- the "Passed, waits for the one ahead" and "Being repaired" states live: every entry was in its gate at the time; they are covered by tests/test_ui_merge_queue.py.
