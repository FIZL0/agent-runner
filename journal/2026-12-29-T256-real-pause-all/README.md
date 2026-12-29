# T256: real pause --all on live runs

- From /tmp (outside a repo) ran `run pause --all`: exit 0, one line per run: agent-lab, agent-runner, openscrap, sa-local-runner paused. openmx and openmx-mods (already paused) were left alone and not listed. `agent-runner list` then showed all six paused. This session (an agent of the agent-runner run) was not frozen (own_key hold works).
- Put things back: `run unpause` in each of the four repos only; all four back to not paused, openmx/openmx-mods still paused as before.

**Not verified**
- A real `unpause --all`: it would also resume openmx and openmx-mods, which the person had paused (and are stopping); resuming them is not mine to do. It is covered by F858b's tests with fake runs.
