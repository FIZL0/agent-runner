# F920 antigravity cap → fallback
- Added `fallback.antigravity_due`, called from `fallback_due` (the reap) when a fallback chain is set: a session on antigravity calls `antigravity.note_cap` (reads `agy usage`, parks antigravity in capped.json), then goes on with `chain_next`.
- A failing `agy usage` is logged and ignored, so the reap goes on.
- Test: test_antigravity_used_up (used-up pool → next chain model, parked; usage left → none).

**Not verified**: a real `agy usage` with a used-up pool (none here at hand); covered by a mocked usage list.
