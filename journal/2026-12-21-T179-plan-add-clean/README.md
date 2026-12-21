# T179: git status clean in a real plan repo after a real plan add

- Cloned this branch to /tmp/t179i/repos/agent-runner (no remote) and ran `queue_looks` with home=/tmp/t179i,
  so it called the clone's real `./run plan add`.
- First try: `plan add` refused the look as "may be the same work" as an open task (here T179 itself). A look
  that only resembles an open task was never queued. queue_looks already skips a key that has an open look,
  so it now passes `--force`.
- Second try (env -i, no git identity): TODO.md left staged; my env's fault, not the code.
- Third try with a git identity: look queued, committed as `plan: add R ...`, `git status --short` empty.

**Not verified**: the remote (ssh) plan add path; no ssh host resolvable from here.
