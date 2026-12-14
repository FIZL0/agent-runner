# T112: F732a's live check, a lane task through a real agent session

- Made the example project (`run demo /tmp/t112demo`), cut its plan to one task `F4 ... | lane: beta`, slots = 1.
- Started the run (`run --attach`, background) on the normal Claude login (no ANTHROPIC_API_KEY set; the run
  showed subscription weekly usage, 97%).
- Log: `F4: starts on branch lane/beta`, the session ran 51 s (15 calls), `landed on lane/beta`, `merged, ticked`,
  `pushed lane/beta -> origin`. lane/beta holds the work and `journal/2026-12-13-F4-daypart/README.md`.
- Then Needs you lists F4 as "landed on branch lane/beta, waits for that branch to merge into the main branch":
  the expected lane behaviour (F732), not a fault. Run stopped after; /tmp/t112demo is a throwaway.
- Result: the check passes; no code change.

**Not verified**: none.

## Retry (after B1148)

The live check passed on the earlier attempt (above); its merge failed the gate twice on tests/test_no_claude.py, which this task does not touch. Re-landed the journal only; test_no_claude.py passes alone on this branch. The live run was not repeated: it already passed and nothing in lanes changed.
