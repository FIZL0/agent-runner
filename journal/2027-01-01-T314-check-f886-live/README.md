# T314 check F886 live (third try)

The runner now runs on current code: my own brief has the F886 parts ("Never touch the main checkout (but its runner.local.toml, below)" and the section "Fix runner settings yourself"). So that half of the check passes.

Searched the journals of agent-runner, openmx, openmx-mods and openscrap for a task since the restart whose fix was a runner.local.toml change: none found. This task needs no settings fix itself, so it cannot show the behaviour.

**Not verified**: a live task whose fix is a runner.local.toml change lands with no Needs you item. No such task has run since the restart, and one session cannot wait for one.
