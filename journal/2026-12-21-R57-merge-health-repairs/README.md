# R57/R58/R59 merge health: repairs (Clay, iFizBox) and waiting (lumen)
Read run.log on omarchy-desktop (ssh), no code changed.
- Clay: 2 gate failures after merge (F381e: a 4-bit PNG test read a sheet F381e rebuilt; F379: csharpier format). Both repaired by the repair session in ~4 min. Real task bugs, not a runner fault. Nothing to fix.
- iFizBox: F600b merged before F600a, whose branch never landed though ticked; its gate failed 5x (4 repair sessions each saying "nothing to repair, merge F600a first"), then parked. B695 repaired once. Cause: merge order -> filed B1199 (hold a task whose --after task is not on main), C109 (stop repairs after a repeated "nothing to repair").
- lumen: T102 gate failed 15:39, its repair waited for usage limits to reset, so the entry sat 5 h 43 min. Not a merge fault -> filed B1200 (merge health ignores usage-limit waits).
**Not verified**: F600a ticked-but-unlanded cause not traced in iFizBox plan; the C109 file guess (merge_repair.py) may be wrong.
