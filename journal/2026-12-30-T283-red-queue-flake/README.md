# T283: tests/test_red_queue.py deterministic

No gate log of the three flakes was kept (gates/, run.log, flakes.jsonl hold only the verdict), so I reproduced it:
10 parallel runs gave 1 failure, `t_gate_names_no_retest`: "nothing parked". Q2's gate ran on the red tip; the
test's fixer landed the fix 1 s after seeing it filed (a fixed sleep), so by the time Q2's failure was checked,
main was green and Q2 was parked.

Fix (test only):
- the fixer waits until both entries are held (`red_queue.WAITING`) before landing the fix, instead of sleep(1);
- it lands the fix holding `state.LANDING`, as a real landing does, so the runner's own commits in the checkout
  (F800 plan commit, ticks) never pick up a half-written tick; each step is idempotent and it ends only once
  main itself has no RED and the fix ticked.

After: 16 and 24 parallel runs all passed, plus 5 in a row.

The product race (entry parked when the branch moved between its gate and the red-main check) is filed as B1335.

**Not verified**: the gate logs of B1324/B1327/B1286 (not kept), so it is not proven those were this same race.
