# F663 Needs you: newest first by default

Flipped the default `[run] needs_order` from oldest to newest (config, needs_cfg, in_order, docs). The run page gets its order from the same Python list (needsShown in page/010-plan.logic.js only filters answered items), so no JS change. A set `needs_order` is kept. Test: test_plan checks the newer of two stamped items comes first by default.

**Not verified**: none beyond the gate; page order not screenshotted (same list as `run needs`).
