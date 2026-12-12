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

## Second attempt (2026-12-12)

The first attempt (wip/F784) was parked because the merge gate failed in tests/test_control.py: the control
brief was over 9,500 chars on main itself (F777's lookup rule pushed it past), not by this task. Brought the wip
code over as is (main had not changed those files) and cut the control brief back under the cap: a shorter
LOOKUP_NAMES (same rule, all words its test checks), shorter push, DECIDE, other-repo, since and NO_BANG wording
(the HARNESS_FIT copy of the push paragraph changed with it). test_control, test_guide_control, test_brief_lookup,
test_brief_asks, test_feed, test_bug_evidence, test_brief pass. test_runner (18 FAILs in the done/gate block) and
test_settings (2 FAILs) fail the same on main in a detached worktree: not mine.

**Not verified**: a live bug task on another project (only unit tests); the whole gate (left to the merge).

Review fixes: "obvious" now needs a why after it (":", "because", a dash, then words); "wrong" alone no longer
counts as a failing-before line. Tried refusing a bug task whose repo keeps a journal but has no entry: it broke
test_done_docs fixtures, and journal_entry reads only notes.md (some journals use README.md), so it would refuse
honest tasks; kept "no entry: not checked" (`--reproduced no` is still refused without a by-hand check).
Kept back some cut wording within the cap ("project", "before you ask"). test_done_docs: 5 FAILs, same as main.

## Retry after B1123
Cherry-picked wip/F784-2's two work commits onto main (dropped its old done commit). guide_control.py conflicted with main's shorter control brief: kept main's text and only added the bug-evidence line to the queue guide section. Suites bug_evidence, control, done, brief, plan pass.
Review: reverted the LOOKUP_NAMES/NO_BANG shortening in guide_text.py (no longer needed after B1123; control and brief suites pass without it).

**Not verified**: the evidence check is a wording heuristic (a line with a failure word and "main/before/old code"); a task with no journal entry is not refused; the named target device is not checked. Deliberate, noted for a follow-up.

## Fourth attempt
wip/F784-3 failed only on a CHANGELOG merge conflict. Merged it onto main, took main's CHANGELOG and plan files (done writes them). Suites bug_evidence, control, done, brief, plan, guide_control pass.
**Not verified**: the whole gate (left to the merge); a live bug task on another project.
Review (4th): removed the unused _FAIL pattern; a linked repeat now quotes the old task's Check line when DONE.md has one. Kept as decided: no-journal not refused, wording heuristic, two shared words to link (three missed the issue's own example).
