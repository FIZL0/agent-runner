# B1101: upgrade says "already the latest" while the run is behind main

- Reproduced: tests/test_watch_upgrade.py fails on main's code (no way to tell the run is behind main; upgrade only logged "already the latest").
- Fix: code_start writes the run's code tree to .git/agent-runner-run-code; upgrade() with no new version calls upgrade_note, which compares main's agent_runner tree with the run's: when they differ it says the run restarts on main's merged code once no merge is under way, and in the run process sets RESTART.
- Slip: ran `git stash` by mistake once to get the before run; popped it back at once, nothing lost.

**Not verified**: the restart of a live run after `agent-runner upgrade` from another terminal (needs a run that is up; watch_code does that restart, unchanged here). With auto_upgrade off the note still says it restarts, though the run asks a person instead.
