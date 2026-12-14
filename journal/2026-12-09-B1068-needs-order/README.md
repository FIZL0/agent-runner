# B1068 Run page Needs you list in needs_order

- Reproduced: new test `test_needs_order_b1068` failed on main (rows kept the waiting list's order; 'oldest' ignored).
- Fix: `ui_model_need.needs_in_order` sorts the outermost `needs_rows` (plan, goal-held and edits-held rows) by
  `P.in_order` with `[run] needs_order`; an unstamped row takes its ask file's mtime as its stamp.
- After: the test passes (newest first, 'oldest' reverses, unstamped item with a fresh ask file is not last).
- Fallback is the ask file time, not the plan's added time: the plan has no per-task added time to read cheaply.

**Not verified**: the live run page by eye (the model test covers the order the page draws).
