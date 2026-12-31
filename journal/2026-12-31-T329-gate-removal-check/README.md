# T329: real gate tree removal check (F911a)

- Dry run on rycs over all 37 real gate trees: none qualifies (old_gates empty). Two are older than 7 days
  (openmx-mods gate2 10 d, sa-local-runner gate3 16 d) but are kept: HEAD is a detached test-merge commit on
  no branch. Nearly every gate tree is in that state, so the watcher rarely removes anything. Filed R227.
- Real removal with real git and disk: a throwaway repo with a worktree at /tmp/t329/gates/gate1, clean_gates
  with now+8 days removed it (size reported) and `git worktree prune` dropped its record. Temp files removed.
- No code change.

**Not verified**: a removal of a real project's gate tree on rycs: none qualifies today (see R227); I did not
force one, since the safety check is the point.
