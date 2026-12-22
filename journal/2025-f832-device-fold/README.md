# F832: one Needs you item per missing device

- Found B1191/F793 already fold by device for shared tools named in the ask text, and recheck.round_ already reopens every task whose `--recheck` passes (one probe per check).
- Added `need_device_fold.fold_by_device`: BLOCKED/CONFIRM asks whose recheck shares a `host:NAME` or `tool:NAME` check become one card (`device`, `folded`, a note naming the device and the fix); answering it by hand answers all (F793 `folded` map). Chained into `ui_model_need.needs_rows`.
- Test: tests/test_need_device_fold.py (two on host:mba fold; mba back reopens both).

**Not verified**: the look of the folded card on the live page (it reuses the existing folded-card drawing, no page change); tasks blocked on a host without `--recheck` are not folded by this (no check to group or reopen by).
