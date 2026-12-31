# B1364 openmx repair target/debug kept for "hand-made folders" (call, first-draw, materials)

- Looked at the names on this machine: in every openmx worktree (`~/repos/openmx-slots/{s1,s2,fix1,merge,...}/target/debug`)
  `call`, `first-draw`, `materials`, `see-through`, `openmx` are **files**, the ELF binaries Cargo puts straight in a
  profile folder for the crate's `[[bin]]` targets (`crates/game-render/src/bin/first-draw.rs` etc.), with their `.d`
  files. So they are tool output, all of them, and may go with the profile.
- The repair worktree (`openmx-slots/repair`) no longer exists on this machine, so the 62G folder cannot be looked at.
- Current build (main at this branch's base, after B1285): `holds_own()` on the debug profiles of s2, fix1, merge says
  False, and `held_files()` names nothing under `target/debug` (only target/tmp, dist, kit.toml…). So today's code
  cleans such a profile; the keep was from before B1285 (which made repair/ walked) or from a profile state not seen.
- Not reproduced: no check fails on main. Added `test_bins` in tests/test_build_clean.py: a repair worktree's Cargo
  profile with those binaries, `.d` files, build/, examples/, incremental/ is cleaned and not held. Passes on main
  (so it proves nothing about a fix; it guards the behaviour).
- No code change.

**Not verified**: the original 62G repair folder itself (gone); whether a future repair worktree on openmx is cleaned
in the live run (needs a repair to happen and 3 days quiet).
