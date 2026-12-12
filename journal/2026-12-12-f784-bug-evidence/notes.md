# F784 — bug fixes need evidence (issue #17)

F776 had already added `--reproduced yes|no|obvious`, the by-hand list and the Still broken reopen. What was
still a bare claim, now checked (new `agent_runner/bug_evidence.py`, hooked in `done_refusals.outcome_refusal`):
- `--reproduced yes` needs a journal line showing the check failing on main / before the fix.
- `--reproduced obvious` needs the journal to say why it is obvious.
- `--reproduced no` with no `--skipped-check --by person|device` is refused: block with "couldn't reproduce".
- `plan add B "... still ..."` names the ticked task it repeats (by id, or by shared words) and asks why its check missed.
- Brief's bug prompt says so.

Decision: a task with no journal entry is not checked for journal lines (tests and repos without a journal).

tests/test_done_docs.py fails the same on the base commit (checked in a temporary worktree): not mine.

**Not verified**: a live run on another project; only unit tests here.

Review: added the control-session guide line; tightened the failing-before and obvious checks ("not obvious",
"tests pass" no longer count). Left as decided: no journal entry is not checked; F-kind bug reports are not
checked (only B tasks, as F776); no device-name check on the journal line (cannot know the target in general).
