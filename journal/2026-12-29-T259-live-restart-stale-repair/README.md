# T259: live check, automatic restart while a stale repair waits

Read .runner/run.log (live run). 2026-12-29: R191's gate failed at 14:50:26 ("out of the queue for a repair"),
no repair session was ever started for it. At 15:36:12 the run restarted; R191 was re-queued at 15:36:20
("finished, not merged yet; merging it now"). Same again at 18:49 (restart on 0.154.1, R191 re-queued).

Result: the restarted run does pick the stale repair up again (good), but the restart was not freed by
B1239's stale_repairs() exemption: R191 is named among the merges holding the restart, which only went
because of the 3600s "restarting anyway" fallback. Filed B1312.

**Not verified**: why stale_repairs() missed R191 (not debugged here; B1312's job).
