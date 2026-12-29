# B1285: clean old build output while a run is up; walk repair/, .spare-*, gates/gate*

Before (main's code): new `test_running` in tests/test_build_clean.py failed:
- `FAIL idle slot of a running project: cleaned` (got `[]`: clean_builds bailed on a run that is up)
- `FAIL the trees walked`: got `['s1']`, want `['.spare-3', 'gates/gate2', 'repair', 's1']`

Fix (agent_runner/build_clean.py): `trees_of` also lists `repair`, `.spare-*` and `gates/gate<N>`;
`clean_builds` uses `_may_clean`: run off, or run up and the worktree not in the project's busy slots.
Gates and repair at work are told by a process's cwd in them (`worked_in`), and all output must also be
quiet for BUILD_QUIET (3 days), rechecked just before each removal.

After: the same suite passes; tests/test_vitals.py passes. Old tests that meant "run up keeps it" now mark
the worktree busy.

Decision: busy is `Project.busy` (running slots s<k>) read at the walk; merge/gate/repair have no busy
entry, so their guard is the process cwd plus 3 quiet days. Trim builds' list (trim_plan) also sees the
new trees, which is wanted.

**Not verified**: a real long-running run freeing space on this machine (needs days of quiet output; the
unit tests cover the logic with aged folders).
