# F934: guard slot sessions from committing in the main checkout

R255 found no runner step that stages drafts in the main checkout; the likeliest writer is a session using
main-checkout paths (cd there, then git add/commit). Added `gitops.guard_main`: a pre-commit hook in the shared
hooks folder that refuses a commit whose top-level is the main checkout when `AGENT_RUNNER_SLOT` is set
(escape: `AGENT_RUNNER_MAIN_OK=1`). It never replaces a foreign hook and does nothing when `core.hooksPath` is set.
`push` installs it (every task push goes through there), so it appears on the first push after landing.

Mishap that proves the point: my first edit was a shell append run after `cd /home/rycs/repos/agent-runner`,
so it landed in the main checkout's gitops.py. Moved it to the worktree as a patch and restored the main file
(`git restore` of that one file, my own unstaged change).

Limits: git has no hook for `git add`, and plain file writes cannot be hooked, so a staged draft is still
possible; only the commit is refused. B1370 (stale_main.py) still clears a staged draft before a merge.

**Not verified**: the hook in a live run (it installs at the first push after merge); tested in temp repos
in tests/test_gitops.py.
