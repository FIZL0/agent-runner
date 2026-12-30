# T267: check the io pressure hold across live runs

- The shared budget folder now holds notes from 4 real live runs (openscrap, agent-runner with 47 live, sa-local-runner, agent-lab), so the runs restarted on F859 code.
- The real run.log shows 24 `machine busy: io pressure 42–54% … (limit 40%): no new task or gate starts until it eases` lines on 2026-12-29, the first at 16:02. In the minutes after 17:15:53 the log shows no new task starts, only finishes and merges.
- Live io pressure was low here (avg60 about 1–2%), so I called `hold()` with limit 1 against the real /proc/pressure and the real notes. It returned the reason, so other live runs count toward the hold. With limit 40 it returned ''.

No code change.

**Not verified**: I did not make real io pressure past 40% on purpose, because that would slow every other session on the machine. The run.log lines are the real record of it happening.
