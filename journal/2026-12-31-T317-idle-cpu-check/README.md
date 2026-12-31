# T317: idle-run CPU check after B1352

Result: the check **fails**: B1352's fix did not bring an idle run under 5% of a core.

How: the main run here keeps slots busy, so I made a demo project (`run demo /tmp/t317demo`), emptied its TODO,
started `run run 3` on it (it went idle: no task to start, weekly cap stop too), and read utime+stime+cutime+cstime
from /proc/PID/stat.

- first 600 s (after 20 s warm-up): 3165 ticks = 5.3% of a core
- next 300 s: 2254 ticks = 7.5% of a core (rising)
- per thread at ~16 min: main thread 32 s, `memory_watch` thread (loop.py:926, watch_guard.py) 19 s

Filed B1355 to fix it. Demo run stopped and removed afterwards.

**Not verified**: no profiler (py-spy not installed), so what the main thread spends its time on is unknown.
