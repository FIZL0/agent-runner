# T219: live check of Runner decides (journal and /since)

Looked for evidence that a live session, reopened by Runner decides, wrote "runner decided" in its journal and summary.
- `agent_runner/runner_decides.py` sends NOTE/BEST_NOTE asking for exactly that; `tests/test_runner_decides.py` covers the reopen.
- `grep -rli "runner decide" journal` finds only F840b's own journal; run.log has no Runner decides answer since F840b landed.
  So no person has tapped Runner decides on a real DECIDE card yet: there is no live session to inspect.
- I did not fake one: making a DECIDE in the live run and answering it for the person would put a false choice into the real plan.

No code change.

**Not verified**: the live behaviour itself. It needs a person to tap Runner decides on a real DECIDE or concept card; then the reopened task's journal and /since line should say the runner decided.
