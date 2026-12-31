# Where the disk goes (R219, corrected and finished by R221, 2026-12-31)

Read only. Sizes below are `btrfs filesystem du -s` **Exclusive** (what deleting really frees), one at a time under `nice -19 ionice -c3`; R219's plain `du` figures were close (gates du 535 G, btrfs 533.4 G) because almost nothing is reflink-shared (shared sets are 20-100 MB per tree). rycs `/` is 1.9T, 83% full (326 G free).

## Corrections to R219
- "Gates are never trimmed" was wrong: `gate_pool.py:217` `_trim` runs `slots.trim` on a gate's worktree, but only at `gate_pool.py:257` (`_run`, just before a gate starts in that very worktree), and `slots.trim` (`slots.py:770`) returns at once when the tree is under `slot_max_gb` (50 GB, `config.py:282`). A gate that never runs again is never looked at.
- "All nine openmx gates last touched Dec 21" was wrong. Folder dates: gate1 12-28, gate2 12-27, gate3 12-26, gate4..9 12-21.
- The tmp finding is replaced below: the session folders are not "ended and kept", they are in a layout the cleaner does not look at.

## rycs (`~/runs`), exclusive GB
| tree | GB | last used | notes |
|---|---|---|---|
| openscrap/repair | 176.4 | 12-21..25 | all `target/`, source 3 MB |
| openmx/gates | 533.4 | see below | gate1 50.5 (12-28), gate2 63.1 (12-27), gate3 117.8 (12-26), gate4 59.5, gate5 59.8, gate6 59.8, gate7 59.8, gate8 31.1, gate9 31.1 (all 12-21) |
| openmx/repair | 61.7 | 12-25 | |
| openscrap/tmp/claude-1000/s | 39.6 | last writes 12-26..12-30 | 326 session folders, none matched by the cleaner |
| openscrap/gates | 36 | | `gates_max = 1` in `~/repos/openscrap/runner.local.toml:14` |
| openmx/tmp | 14.5 in `claude-1000/s` (263 folders, last writes 12-09..12-28); 0.1 loose files | | |
| openmx-mods (runs) | 64: gates 22.4, repair 16.0, s1 8.9, s2 8.9, tmp 4.2 (6.5 total), s3 0 | 12-21 | its own `~/repos/openmx-mods` is 48 GB (target 29.6, iso 12, out 5.3, extracted 1.9): the person's own build and game files, not runner waste |
| /tmp | 23 GB, **tmpfs, i.e. RAM** (63 GB tmpfs, 85 GB of 124 GB available): r103.a 3.4, openmx-cross 3.4, claude-tmp 2.3, 5132 `access-test-config-*` dirs | | |
| `.runner` logs | agent-runner 836 MB (harness-sessions 430), openmx 502 MB, openscrap 142 MB | | small |
| ~/.cache | 38 GB: yay 11.4, uv 6.3, openmx 2.8 | | not runner, not looked into |

## omarchy-desktop (`/` 3.7T, 75%, 958 G free), exclusive GB
- sunbird 43: s1 25.4 (a slot), gates 10.7 (8 gates, last 12-28/12-30), repair 3.2, fix1 0.4, merge 0.2.
- opentennis 41: gates 17.2 (5 gates, 12-27..29), s1 10.0, pcsx2 9.1, wt 2.3, rest < 0.2.
- partyboard 28: s1 13.2, gates 8.0 (gate1 12-26, gate2/3 12-21), repair 3.9, s2 0.8, s3 0.2.
- `~/.cache/claude-tmp/claude-1000`: 62.5 GB, 1423+ small entries and ~620 session folders in `s/`, last writes: 12-27 2.7 GB, 12-28 23.1, 12-29 24.5, 12-30 12.6, 12-31 0.09 (3 folders; maybe live). So ~62 GB is older than a day. Some trees inside are not readable by the user (`a64prefix.workdir/private/work`, wine), so `rm` there may need chmod.
- /tmp 1.7 GB of 16 GB tmpfs; RAM 30 GB, 13 GB available: fine.
- `.runner`: iFizBox 2.6 GB, Clay 0.56, partyboard 0.26, sunbird 0.22.

## Why the cleaners leave each of them (from code)
1. **Session temp folders (116 GB: 39.6 + 14.5 + 62.5).** `vitals.session_folders` (`vitals.py:~897`) looks only at `claude-*/<slug of worktree path>/<session>` and `SESSION_DIR` (`vitals.py:71`) is a UUID. On both machines Claude Code now writes `claude-1000/s/<12 digits>/scratchpad/...`: the project folder is called `s`, the session a 12-digit number. Neither matches, so `clean_plan` (`vitals.py:991`) never lists them and `auto_clean` (`vitals.py:1034`) never removes them. The ended-session test itself (`session_ended`, ENDED_AFTER 1 h, `vitals.py:65`) would pass for nearly all of them. This is the one fix that needs no yes.
2. **Gates (openmx 533, openscrap 36, desktop 36).** `gates_max` defaults to half the cores (`gate_pool.py:23`): 16 on rycs, and openmx sets none, so all nine gates are inside the pool and the "above gates_max" whole-clean (`extra_gates`, `gate_pool.py:359`, run once per pool) skips them. Each is shrunk only before a gate starts in it (`gate_pool.py:257`) and only over 50 GB, and then only the least recently written build parts. The low-disk clean (`loop.py:381` `clean_gates`) needs free < `min_free_gb` (10 GB by default): 326 G free, never fires. `vitals.trim_plan` (`build_clean.py:352`) does list gates (`trees_of`, `build_clean.py:162`), but only as a button the person presses (`vitals.py:1690`), nothing runs it by itself.
3. **repair (176 + 62 + desktop 7).** Not touched by `slots.trim` or the low-disk clean (they go through slots, merge, gates, fix only: `loop.py:371-390`). `trees_of` lists `repair` for the Trim builds button only; `auto_clean` handles tmp only. `worktree` Clean items need `worktree_merged` and a project with its run off.
4. **openmx-mods runs, sunbird/opentennis/partyboard slots (s1..s3).** Slot trees are trimmed only when free and over 50 GB (`slots.py:770`), and they hold their builds on purpose. Sizes under 50 GB are never reduced.
5. **/tmp.** Nothing in vitals or slots visits `/tmp` except as a tmp root for session folders (`tmp_roots`, `vitals.py:886`), and only for the UUID layout. rycs /tmp is tmpfs: 23 GB of RAM cache that the OS reclaims only if free; harmless today.

## Ranked by GB really freed
| # | action | GB | rebuild | who decides |
|---|---|---|---|---|
|1| openmx gates 4-9 (unused since 12-21) | 301 | one cold build per gate when next used | by itself when idle + clean + pushed |
|2| openscrap/repair target | 176 | one cold build at next repair | by itself when idle |
|3| session temp folders in `claude-*/s/*` older than 1 h, both machines | 117 | none | by itself (ended-session rule); fix the layout match |
|4| openmx gates 1-3 (used 12-26..28) | 232 | cold builds | needs a yes (age limit) |
|5| openmx-mods runner trees | 64 | cold builds | needs a yes: a project whose tree is used 12-21 and earlier |
|6| openmx/repair | 62 | cold build | by itself when idle |
|7| openscrap gates | 36 | | by itself |
|8| desktop gates 36, repair 7 | 43 | | by itself |
|9| rycs /tmp 23 (RAM) and `.runner` 1.5 | small | | leave |

## Options needing a yes
- Gate age limit: 3 days (frees gates 1-9 but gate1/2/3 are 3-5 days old) / **7 days (recommended: frees 4-9 now, 301 GB)** / keep last 2.
- openmx-mods (~/runs/openmx-mods, 64 GB): remove its idle gates and repair / leave.
- Shared target dir across gates (saves ~400 GB on an ongoing basis but may cause lock contention): trial / no.

## Not verified
- Whether any gate or repair tree holds uncommitted or unpushed work (not read: a git status in each was out of scope for a size study; the F911 fix must check it per tree).
- Whether the 12-30/12-31 session folders are live (no per-folder process check was run; they are the newest and left out of the 117 GB above only for those 3 desktop folders).
- ~/.cache and `.runner` internals beyond top sizes.
