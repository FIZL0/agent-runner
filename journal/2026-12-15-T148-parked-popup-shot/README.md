# T148: screenshot of a real parked item's popup (F806's skipped check)

Checked; no code change needed.

- The live run page (server started 20:38, before F806 landed at 23:52) still drew the old wall of text for F767g, because its process runs the old code.
- So I served the main checkout's real state with this worktree's (post-F806) code, on 127.0.0.1 at a spare port (`serve_real.py`), and screenshotted F767g's Needs you popup at 390px:
  - `f767g-new-390.png` (light): "Failed 6 times: 3 conflicts, 3 test failures." then six attempt lines, each with Details; no cut paths. "Also waits on this" has a heading, body-colour text, 2 lines each with "Show more".
  - `f767g-details-dark.png` (dark, first Details open): the wip branch and the whole path `/home/rycs/repos/agent-runner/.runner/fixer.log`, wrapped, not cut.
  - No sideways overflow in either.
- Small thing seen: the title still names "parked as wip/F767g-5, wip/F767g-6" and "2 times" while the Why counts 6 attempts (the count is from the ask's text, attempts from the ledger). Readable; left as is.

**Not verified**: the live run page itself shows the new card only after its server restarts (it runs pre-F806 code); not restarted here because it is the person's running server.
