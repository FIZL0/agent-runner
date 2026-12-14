# T129: check the merge queue on the live run page

- `run status` showed a live merge queue: 10 in order, 10 of 16 gates running (B1127, F785, T131, F782, T102, …).
- `run shot https://omarchy-corsairai.beetal-ling.ts.net:8771/p/agent-runner/#status --width 390 --wait '[data-k="mqueue"]'`:
  the Running now view shows a "Merge queue" section with the same 10 tasks in the same order, each "Gate running N min",
  heading "10 in order · 10 of 16 gates running". No sideways overflow at 390px.
- No code change needed.

**Not verified**: the Passed / Being repaired / Waiting for a gate wordings live (no entry was in those states at the time; unit tests cover them).
