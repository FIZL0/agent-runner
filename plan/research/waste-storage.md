# Where the disk goes (R219, 2026-12-31)

Read only; du run with nice/ionice, one at a time. Sizes are du (apparent per-tree, so reflink-shared blocks may be counted more than once; `btrfs filesystem du` was not run, see Not verified).

## rycs (/ 1.9T, 83%, btrfs)
| project | size | split |
|---|---|---|
| openmx | 707G | gates 535G (9 gate trees, 61-119G each, almost all `target/`; last used Dec 21), repair 62G, s1 41G, s2 40G, s3 13G, tmp 15G, pcsx2 1.7G |
| openscrap | 333G | repair 177G (all `target/`, source is 3 MB), s1 45G, tmp 39G, gates 36G, s2 32G, fix1 5G |
| openmx-mods | 64G | not split |
| rest (agent-runner 1.2G, ps2-decomp-kit 1.6G ...) | small | |

## omarchy-desktop (/ 3.7T, 75%)
lumen 123G (s1 65G, gates 54G, fix1 4.6G, repair 40M), sunbird 43G, opentennis 41G, partyboard 28G, openscrap 18G, ~/.cache/claude-tmp 62G.

## Findings
1. Gate trees are the biggest waste: openmx gates 535G + openscrap 36G + lumen 54G. Each holds a full Cargo `target/` (e.g. gate3 118G of 118G). All nine openmx gates last touched Dec 21 (10 days). Rebuildable: yes, a cold Rust build (tens of minutes to hours for openmx). The same dependencies are built nine times, once per gate; one shared CARGO_TARGET_DIR would keep them once.
2. `repair` worktrees: openscrap 177G, openmx 62G: 177G is target/ with 3 MB of source. Rebuildable; likewise per-worktree builds.
3. Slot worktrees s1/s2/s3 (30-65G each, per project) hold their own target/ too, in use, kept by design.
4. tmp: openscrap 39G, openmx 15G; claude-tmp on desktop 62G: session temp folders; ended-session ones are safe to remove, last use unchecked per folder.
5. Why the cleaners leave it (from reading slots.trim docs): `trim` only runs on a free slot worktree or the merge worktree, and only when over `slot_max_gb` (it then drops incremental/ first, then least-recent ignored parts). Gate, repair, tmp and claude-tmp are not slot worktrees, so trim never visits them; build_clean.sweep_stale only drops older builds of the same artifact inside a worktree it is given. Neither knows gates. Not checked against vitals/auto_clean code in depth.

## Ranked fixes (GB freed vs rebuild cost)
| # | fix | GB | rebuild | who decides |
|---|---|---|---|---|
|1| remove gates not used for N days (openmx 535, openscrap 36, lumen 54) | ~625 | one cold build per next gate | safe by itself if no uncommitted/unpushed work and no run in it |
|2| remove target/ of repair worktrees (177+62) | ~240 | one cold build on next repair | safe by itself when idle |
|3| ended-session temp folders: tmp (54) + claude-tmp (62) | ~116 | none | safe by itself |
|4| share one target dir across gates | 400+ saved on ongoing basis | none after first | needs yes (changes build setup, can cause lock contention) |
|5| openmx-mods 64G, sunbird/opentennis/partyboard (112G) | unknown | unknown | needs yes: not analysed, may be the project's own files |

## Options needing a yes
- Gate age limit: 3 days / 7 days (recommended) / keep last 2.
- Shared target dir across gates: yes (recommended after trial) / no.
- openmx-mods and desktop projects: look at them next, or leave.

## Not verified
btrfs reflink sharing (`btrfs filesystem du`) not run, so true freed space may be below du figures; per-folder last-use for tmp/claude-tmp; unpushed state of gates; openmx-mods and desktop projects' internals; whether vitals/auto_clean has more rules than read.
