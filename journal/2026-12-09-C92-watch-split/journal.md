# C92 split watch.py
Moved runner_procs and mem_hogs (the memory part that patches nothing on watch) to watch_mem.py; watch re-exports them. Usage, upgrade and temp parts left: tests patch their state on watch, so moving them would break the patches.

**Not verified**: none
