# T280: B1304a's skipped check (low-memory spell, two runs live)

Did: added `test_low_memory_spell_two_runs_live` to tests/test_watch_mem.py. Two runs, each with a real
gate process (merge worktree) and a real slot process (~1.2 GB resident each), run the real `memory_watch`
loop once each, sharing one memory-guard folder, with /proc/meminfo faked to 2 GB available of 128 GB.
Result: only run p's slot process is ended; no gate is; run q's guard holds back (shortage_turn). No code
change was needed: B1304a behaves as described.

Tried: first run failed because watch_guard imports `C`/`SLOTS_DIR` by name; patched those too.

**Not verified**: a real memory shortage on this machine. I chose not to cause one: it is shared with
other agents' sessions, and a real spell would make the guard (or the kernel OOM killer) end their work.
os.kill was recorded, not sent. MemAvailable is faked; everything else (proc scan, gate detection,
the flock'd shared turn file) is real.
