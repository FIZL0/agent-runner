# B1267 short label titles and gates running count

- Added tests first; on main's code they failed: "short label kept", "three-word label kept" (short_title gave "Lite") and "only the gate really running counts" (running was 3, not 1).
- Fix: short_title keeps a lead of up to three words before a colon; merge_queue_rows counts testing entries without wait/paused.
- Obvious: both are wrong lines pointed at in the brief (the colon split, the running sum).
- After: test_plan_concepts, test_ui_model_mqueue, test_pitch, test_runner pass.

**Not verified**: none
