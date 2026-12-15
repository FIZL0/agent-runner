# F806: Needs you card for a parked merge

- New `agent_runner/park_why.py`: reads a parked merge's "Why: ..." text into one entry per attempt (cause:
  merge conflict / test file failed / other; repair result), counts causes ("4 conflicts, 2 test failures"), and takes
  full paths from the ledger (the plan line cuts them at 160 chars, e.g. `/home/ryc`). Lines never hold a path.
- `need_detail.detail`: drops the Why wall from the ask, gives `why` = the count and `attempts` = the list.
- Page: new `011-needtries.logic.js` / `.css`: the attempts as a list under Why, each with a Details fold of full
  paths; "Also waits on this" notes get a heading, body text colour (`--fg`), 2-line clamp with Show more.
- Rule added to docs/style/states.md.
- Decision: the brief named `agent_runner/web/needs.py`, but `agent_runner/web.py` is a module, so a `web/` package
  would shadow it; used `agent_runner/park_why.py` instead. Test file is `tests/test_needs.py` as asked.
- Mistake: my first edit of need_detail.py hit the main checkout by a wrong `cd`; I moved the diff into the
  worktree and restored that one file in main (it had no other changes).

- Review follow-ups: the card face (`ui_model_queue`: the row's `ask`) now reads the ask without the Why run plus
  the count; lines drop the wip branch (it moved into Details, which every attempt now has); Show more only for a
  note over 140 characters.

**Not verified**
- No screenshot of the popup with a real parked item: no parked merge exists in the demo; the markup is checked by
  the node test only.
