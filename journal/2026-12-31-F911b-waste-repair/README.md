# F911b: waste watcher removes idle repair trees' build output

- New `agent_runner/waste_repair.py`: each project's `<run home>/repair` tree that has had no repair for a day
  (waste_gates.last_used), no process in it, and HEAD on a branch or remote loses its build output
  (build_clean.trim_folders, the same safe list Trim builds uses). The tree stays. Hooked into
  `waste.look_disk` (hourly, "end" mode only), logged as kind `build`.
- Decision: uncommitted files do not keep the build output (unlike gate trees). openmx and openmx-mods repair
  trees each hold only an untracked plan/LESSONS.md left by a repair session; ignored build folders are all
  that is removed, so such files are never touched.
- Tests: tests/test_waste_repair.py on made-up git worktrees: idle, recent, dirty, unpushed, busy, symlink.

## Before/after on rycs (omarchy-corsairai), run by hand with clean_repairs
- before: /home 1.4T used, 520G free; openscrap/repair 177G, openmx/repair 62G, openmx-mods/repair 17G
- removed openscrap/repair/target/debug (177 GB)
- after: 581G free; openscrap/repair 635M; openmx 62G, openmx-mods 17G unchanged
- openmx stays: its target/debug holds hand-made folders (call, first-draw, materials...), which build_clean
  keeps as possibly someone's. Filed B1364 (low) to decide.

## Not verified
- The hourly hook in a running Runner Home: not watched live; the same function was run by hand above.
