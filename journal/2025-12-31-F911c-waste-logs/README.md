# F911c waste watcher: logs, temp folders, merged worktrees

Added agent_runner/waste_logs.py: ended session logs (.log beside a .exit) over 5 MB idle a day go; big logs
with no .exit (slot logs) are one Clean choice each with size (`choices`); this repo's own /tmp folders
(mkdtemp prefixes found by grep) idle a day go; task worktrees idle a week, clean, HEAD on a remote and on
main go via `git worktree remove`; dirty or unpushed never. Tests on made-up trees and a real git repo.

Not wired into waste.py's tick: that file is outside this task's files; filed as a follow-up.

**Not verified**: before/after sizes on this machine (not wired in yet, so nothing runs here).
