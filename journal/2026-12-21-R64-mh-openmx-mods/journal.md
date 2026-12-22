# R64 merge health: openmx-mods repairs
Cause (openmx-mods run.log, 2026-12-21): C12 hit "unrelated histories" (127 commits, parked as wip); T14 failed its gate repeatedly because the gate checkout lacked the openmx/iso/extracted/out links (fixed by repair commit in check.sh, 19:01); T13 failed because its appended lines overlapped T14's (Cargo.toml, build.sh, notes), fixed by a repair commit. All project-side causes, already repaired; no agent-runner code fault. No follow-up filed.
**Not verified**: none (log read only).
