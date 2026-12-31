# B1337 Lab row opens the agent-lab project; old built-in /lab removed

- Before (main): `python3 tests/test_lab_proxy.py` with the new checks: FAIL "/lab no longer serves the old lab page", FAIL "/lab/here is gone too", FAIL "the Lab row is on Tools, opening the agent-lab project".
- Fix: web.py no longer routes /lab (GET and POST) to web_lab; 150-shared.js `labHTML` now shows the row only when Runner Home lists agent-lab (key `agent-lab` or a root ending in /agent-lab) and its Open goes to that project's run page (`projectHref`). The /lab/here fetch is gone.
- After: same suite, 0 FAIL. Joined page JS passes `node --check`.
- The row lives on Tools > This machine (where it always was), on Runner Home and every project page reached through Home. A project page opened on its own run's address (not via Home) has no project list, so the row is hidden there.
- Follow-up C122: concept cards still link lab concepts to /lab; web_lab's route code is now unused.

**Not verified**: no screenshot of the Tools page with agent-lab listed: the live Runner Home runs main's code, and starting a second Home from this worktree would clash with it.
