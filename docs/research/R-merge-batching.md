# R-merge-batching: merge queue throughput (R217)

## What already exists (found in code and log)

- Batching is done. `merge_batch` in `agent_runner/merge.py` builds one merge of a task plus its riders and runs
  one gate on it. Log 2026-12-31: 05:37:17 landed 4 tasks on one gate; 07:18:52 landed 3; 05:39:20-23 landed 5.
  So "24 tasks on 6 gates" is the batch working.
- Running only the touched tests is done. `[run] test_since` (runner.toml, config.py:117) runs the suites a change
  touches; `full_every_hours = 24` forces a whole `test`. Log 2026-12-31: 155 "the gate tests what changed since"
  lines, 2 full-gate lines. 503 suites exist, so a full gate is the ~20 min cost. Releases run no suite (B1099).

## Measured (.runner/run.log, .runner/gates, 2026-12-31)

- `.runner/gates`: 203 pass records, 56 failed = 22% of gate runs red. Log: 269 "gate passed", 19 "a gate failed; gated alone on main".
- Landings come in bursts (00:02-00:41, 07:06-07:18: 3-8 tasks each) with 18-40 min gaps (05:19 -> 05:37 = 18 min, one gate).
- The costly pattern is a red batch. 07:52:50-54: one failure (F890a) failed B1296a, B1279, B1340, B1323, F901 in the
  same gate. The next gate went red at 08:08:30 (16 min later) on B1349, the next at 08:36 (28 min) on T287. Each red
  gate costs a full gate and removes ONE culprit: k culprits in a batch of N need about k+1 serial gates.
  Same at 05:30-05:39 (T273 red, 5 others waiting).
- 05:28: "33 finished tasks wait for the merge (max_unmerged 32)": new work stalls.

## How others do it

- GitHub merge queue / bors / Zuul: batch N; on red, split in halves and test both (bisect); Zuul tests speculative
  stacks in parallel. Red cost is about one extra gate of wall time when the halves run in parallel.
- Paseo (getpaseo/paseo): not installed here and not looked up (no network check made). As far as I know it gives each
  agent a worktree and leaves merging to the user, no queue; so nothing to copy. Not verified.

## Recommendation

Do not rebuild batching or selective tests. The loss is the red path:
1. Bisect on red: after a red batch run the two halves (in parallel when gate slots are free) instead of dropping
   one culprit per gate. Red batch wall time goes from k+1 gates to about 2.
2. Blame by failing suite: the gate output names the failing suites; a rider whose files do not touch them (the
   map `test_since` uses) stays in the retry and only matching tasks leave the queue.
3. Re-run only the failed suites once before blaming a task (05:09:11 shows low-memory kills counted as red).

## Queued

R217 filed three tasks: bisect on red (merge_retry.py), blame by failing suite (merge_fixable.py), rerun failed suites (gate_pool.py). Ids in the journal.
