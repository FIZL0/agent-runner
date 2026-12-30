# T254: cores shared between real live runs

Looked at the shared budget folder (~/.cache/agent-runner/machine-budget) on 2026-12-29 16:10: four live
runs note there (agent-runner live 34, openscrap 8, agent-lab 2, sa-local-runner 0), all pids alive, so every
loop now runs post-F859 code (no restart needed). `live_counts()` reads all four; `jobs()` gives each run
32 cores // 44 live = 1; this very session was started with MAKEFLAGS=-j2 (cores split over all runs'
live work at its start). io pressure avg60 35% (under the 40% limit), so `hold` said ''. Code unchanged.

**Not verified**: a hold under real pressure past 40% across runs (pressure was under the limit at the time).
