# R56 merge health: 67 repairs, 24 evictions

Same window and counts as R53 (see journal/2026-12-21-R53-merge-health-repairs). Re-read .runner/run.log:
every failure is a gate failure on a parallel task (F824a, B1185, F816a, F758, F823b/c, F767g, B1194, F829a), with
repeats of "repair session committed nothing" within seconds (F816a, F823b: 4 x in 90s), which inflate the count.
Last gate failure 18:51; none to 19:10. Causes (racy tests) were fixed by R53's listed tasks. No product change, no follow-up filed.
Possible small tidy (not filed, count inflation only): count one task once per gate failure in merge_health.stats.
**Not verified**: that the gate stays quiet over a further day (only time tells).
