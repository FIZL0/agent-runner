# T334: run B1371's check (merge held by edits in the main checkout)

- B1371 landed at 01:01 today; the run logs hold no live "held by uncommitted edits" merge since then, and the rules forbid leaving edits in the main checkout myself.
- So I ran B1371's path in `sim.py` against a real git repo with a real uncommitted edit as a stand-in main checkout: `merge_retry.repair` with the real `wait_edits` and `state.edited` (pointed at that repo). The edit was committed 2 s in.
- Result: PASS: no repair session, it waited 2.0 s (until the edits were committed), then returned the rerun why.
- First try failed: the gate log sat inside the stand-in repo and counted as an edit (sim bug, not a code bug).

**Not verified**: a real live run with edits in the actual main checkout (I may not touch it; none occurred since B1371 landed). The runner's log line "held by uncommitted edits in the main checkout, no fault of the code" shows it when it happens.
