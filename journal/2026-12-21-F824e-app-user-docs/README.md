# F824e App user part 6: docs

Added `### App user` to docs/REFERENCE.md (before "## The task list"): the [app_user] block with sunbird's
`scripts/dev-linux.sh vimcord-check` and an agent-lab web page as examples, queueing, brief, filing, cost, privacy,
a sample report, and how it sits beside auto_audit, the by-hand list and 'Check skipped' tasks.
Facts taken from agent_runner/app_user*.py. Check: `grep -n app_user docs/REFERENCE.md` finds it.

**Not verified**: sunbird is not on this machine, so its dev-linux.sh subcommands other than `vimcord-check`
(type, shot, stop) are illustrative, not checked against the script. The agent-lab example's `tools/lab` adapter path is
an example too.
