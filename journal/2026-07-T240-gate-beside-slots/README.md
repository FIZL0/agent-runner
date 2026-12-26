# T240: full gate beside 5 task slots on a real run

Looked at the live agent-runner run (`run status`) at 07:45: run up with 5 slots,
merge queue of 14 with 7 full gates running at once (cap shown as "of 16"),
32 cores, load average 9.65 / 10.40 / 10.66, i.e. roughly a third of the machine.
Gates finished and passed beside the slots (T228, T238 "Passed, waits for the one
ahead"); recent landings (T224, T234, T235, B1257) went through the gate in this state.
No gate in the queue was shown as failing on a timing test.

Note: the shown cap of 16 is higher than F852's cores/4 = 8; open bug B1258
("gates_max and before_start never apply to the merge queue") already covers the
cap not applying, so nothing new filed.

**Not verified**: the outcome of the 7 gates still running at the time of looking;
per-test logs of past gates were not found under .runner/logs.
