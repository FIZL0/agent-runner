# F911 waste watcher disk, part 1: ended sessions' scratch folders

Split: gates -> F911a, repair trees -> F911b, logs/tmp leftovers/merged worktrees/Clean choices -> F911c.

Why they stay: vitals.session_folders globs `claude-*/<project slug>/<session UUID>` only. Claude Code's
scratch lives in `claude-<uid>/s/<12 digits>/scratchpad`: "s" is no project slug and 12 digits are no UUID,
so neither footprint, Clean nor auto_clean ever saw them. Nothing else visits them.

Fix: agent_runner/waste_disk.py finds them; Home's waste watcher (waste.Watcher.look_disk, once an hour,
"end" mode only) removes those idle for a day with no process cwd or open file inside, rechecked just before.
Decision: a day (MAIN_ENDED_AFTER), not ENDED_AFTER's hour, since the name ties to no session id we could
ask about. Each removal is logged in waste.jsonl.

Sizes on this machine (rycs, /tmp): before 94 folders 4668 MB; removed 67, 4587 MB; after 27 folders 81 MB.

**Not verified**: the desktop's share (R221's larger figure) was not measured from here; Home running it on
its own hourly tick was not watched (tests cover the function, the tick only calls it).
