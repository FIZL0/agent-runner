# T162 Look at the Merge queue during a real usage-limit pause

Looked for a live usage-limit pause: no `*.suspended` mark under `.runner/` at 2026-12-17 16:49, so the
run is not paused and the Merge queue cannot be seen in that state now. No code change.

**Not verified**
- The Merge queue on the live run page during a real usage-limit pause: no pause is happening; one cannot be
  made on purpose without spending the account's limits. The unit tests (tests/test_gate_pool.py) cover pause/resume.
