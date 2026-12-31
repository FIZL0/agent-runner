# T287: test_red_queue robust under load

- No failing gate output of test_red_queue was kept after T283 (merge-gate.log is overwritten; the 06:41 copy is a pass).
- Tried to reproduce: 8, 16 and 48 copies at once; 8 copies pinned to 2 cores, 16 pinned to 1 core; 10 in a row beside 4 whole gates. All passed (before the change too).
- Found by probing threads between scenarios: the `merge-queue:main` driver thread of t_red_main_holds_not_parks is still alive when t_gate_names_no_retest starts (it idles up to 30 ticks), and the module globals (state.C/ROOT, red_queue.WAITING, merge.LANDED, merge_run._RUNS) carry over into the next scenario's project. That is a shared-state race between scenarios in one process.
- Fix: the suite runs each scenario in a fresh interpreter (`python3 tests/test_red_queue.py <name>` runs one).
- Check: 10 runs in a row beside 4 other whole gates: all exit 0.

**Not verified**: that the leftover thread was the cause of the gate flakes seen after T283: no failing output of those was kept, and none reproduced here. If it flakes again, the scenario's own output now shows which one.
