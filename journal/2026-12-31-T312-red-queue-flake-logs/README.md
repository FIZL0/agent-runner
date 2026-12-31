# T312: read T283's original flake gate logs

Looked for the gate output of the test_red_queue flakes that led to T283 (B1324, B1327, B1286 on 2026-12-30):
- `.runner/run.log`: only one-line summaries ("failed in the gate and passed alone; a flake").
- `.runner/flakes.jsonl`: test, task and time only.
- `.runner/gates/`, `.runner/slot-gates/`: pass/failed markers keyed by commit, no output.
- `.runner/merge-gate.log`: holds only the latest gate run (overwritten each time).

So the original logs are gone; the check cannot be done. What can be checked: `tests/test_red_queue_moved.py` (B1335's
regression test for the red-tip-fixed-before-check race) passes on this tree.

No code change.

**Not verified**: the original flake failures' tracebacks, which the runner never kept.
