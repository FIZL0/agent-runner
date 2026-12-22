# R54/R55 merge health: F829a waited 1 h 20 min; openmx-mods repairs

Cause (run.log, F829a): queued 17:47, gate failed 18:13 and 18:38 (spare_limit setting test; then done.gate test racing a 0.5 s command_timeout against python startup), repair sessions 18:24-18:51, plan test conflict fixed 18:52. The wait was gate failures from racy tests plus ~25 min gates; the racy test (test_done_gate) was already fixed on main (timeout 3, slow command 30 s), same finding as R53. Repairs/evictions counts (67/24 agent-runner, 5/7 openmx-mods) are the same race. No further code change called for.

**Not verified**: openmx-mods own logs (remote run, stopped) not read; the count is assumed to share the cause.
