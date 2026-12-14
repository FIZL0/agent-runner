# F750 Antigravity CLI as a session provider

Did: `agent_runner/antigravity.py` runs one `agy -p … --output-format stream-json --dangerously-skip-permissions`
session in a worktree and reads its result (status, response, conversation id, usage); `logged_in()` runs
`agy login --status`; `usage()`/`read_usage()` read `agy usage` rows and `held_until()` gives the reset of a
used-up window. `config.CLI_PROVIDERS` names it; `login.login_of('antigravity')` checks the real login.
tests/test_antigravity.py drives all of it with a fake `agy` on PATH.

Decision: not added to `config.PROVIDERS`, since that would route it to the harness loop (harness_model),
which cannot drive agy. Wiring it into the slot loop (picking it for a role, parking on 0%) touches loop files
outside this task's files: left for a follow-up.

**Not verified**: a real agy run (agy is on omarchy-desktop, not this machine); the tier-to-model map is a guess
from R31's model list.
