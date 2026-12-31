# F911a: waste watcher removes gate trees unused for 7 days

- New `agent_runner/waste_gates.py`: finds `<run home>/gates/gate<n>` of every Home project; a tree goes whole
  (rmtree + `git worktree prune`; the pool makes it again via `ensure_worktree`) when its git record
  (HEAD/index/logs) and top folder are older than 7 days, no process has its cwd or an open file in it, `git status`
  is clean and its HEAD is contained in some branch or remote ref. Rechecked just before removal.
- Wired into `waste.py` `look_disk` (hourly, "end" mode only), logged as kind `gate`. waste.py was not in the
  task's file list, but without the hook the module would never run; the change is 8 lines.
- "Last used" is the git record, not a walk of the tree: a walk of 100+ GB of build output every hour is too heavy.
- Pitfall found: plain `git status` refreshes the index and so makes the gate look just used; uses
  `--no-optional-locks`.

## Sizes on rycs
Before: gates total ~176 GB (openmx 116G, openscrap 36G, openmx-mods 23G, …). Dry look found 3 trees over 7 days:
openmx-mods/gate1 (15.9 GB, would go), openmx-mods/gate2 (10.4 GB, kept: HEAD unpushed), sa-local-runner/gate3
(39 MB, kept: unpushed). My dry look ran plain `git status` on them before the fix, which refreshed their index
mtime, so the real run afterwards removed nothing (after = before). They will go 7 days from now.

Kept-as-unpushed: a gate's HEAD is often a merge commit that never landed; the brief says never unpushed work,
so these are kept (conservative). A follow-up could treat a gate merge whose parents are all on refs as throwaway.

## Not verified
- Actual removal on rycs: nothing was old enough after my probe touched the indexes (see above); covered by the
  test on made-up gate trees.
