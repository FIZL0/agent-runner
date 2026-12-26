# F858b pause --all / unpause --all

Added agent_runner/pause_all.py: runs from cmds.device_sessions (list data), acted on via home.run_action (pause/resume), which runs `agent-runner pause` in each project so pause_hold.own_key keeps the caller running. Wired in cli.py before the repo-bound pause path. Tests with fake runs and a call from a temp folder; `unpause --all` from /tmp on this machine said no paused run.

**Not verified**: a real `pause --all` on this device (would pause the person's live runs); own_key behaviour through the subprocess path is the same as Home's, not re-tested here.
