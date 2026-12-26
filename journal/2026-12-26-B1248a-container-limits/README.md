# B1248a: containers a slot starts get the slot's limits, and Pause holds them

Reproduced on main (2031b3191): a detached worktree of main with tests/test_containers.py copied in fails
(`ImportError: cannot import name 'containers'`), and main's slots.py/pause_hold.py name no docker or container
at all: a slot's `docker run` reached the real docker with no limits, no label, and Pause never touched it.

Fix: agent_runner/containers.py. Slot, merge-gate (and so fix/repair sessions, which use merge_env) environments
put `docker`/`podman` shims first on PATH; on run/create (also `container run|create`) they add --cpus (cores /
slots), --memory (the slot's memory cap), --memory-swap (= memory used) and labels agent-runner.run/slot, keeping
flags the command sets. Loop: Pause runs `pause` on the run's labelled running containers, Go on unpauses only those;
a slot's end and stop --force stop them. No engine on PATH: env unchanged.
After: tests/test_containers.py passes (fake docker on PATH); test_slots, test_loop, test_stop_now, test_pause_hold pass.

Decisions: run label = hash of the main checkout's notes dir (stable over restarts). Wiring touched slots.py,
loop.py, stop_now.py with a few lines each (the brief's files alone could not hook in).

**Not verified**: a real docker daemon (none used here; the fake docker checks the argv only); docker ps runs
once per loop tick while paused.

## Second session
The first landing failed the merge gate: test_runner's "each module runner.py was split into is under 1500 lines"
(slots.py reached 1502 with main's F859 lines). Brought the wip hunks over as a patch onto today's main (keeping
main's machine_budget and gate_pool lines), imported containers at slots.py's top and folded the env into the
return: slots.py is 1500. test_containers, test_slots, test_loop, test_stop_now, test_pause_hold, test_runner pass.
