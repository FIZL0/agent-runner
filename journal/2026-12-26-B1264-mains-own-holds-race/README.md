# B1264: t_repair_says_mains_own_holds robust under load

Cause (from the code, not a captured failure): the fake repair said "main's own" on the FIRST repair of ANY task.
Under load M1 or M3 can gate on a stack holding M2 and fail on M2's BROKEN (same race T233 fixed in
t_run_repair_requeues); that task's first repair then claimed main's own, and M2's own repair ran `git rm BROKEN`
on a tree without it (or a second call) and failed, so M2 was parked as wip/M2.
Fix: only M2's first repair says main's own; every other repair removes BROKEN with --ignore-unmatch and
commits --allow-empty.

Obvious: the fake keyed on calls.count(tid)==1 for every tid, a line you can point to.
Check: suite passed 5 runs in a row here (other slots running).

**Not verified**: the original failure was not reproduced on main (load race, once); the fix is reasoned.
