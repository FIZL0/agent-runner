# F648 Bug tasks must reproduce first

- brief.py: `BUG_PROMPT` added to every B task's brief: reproduce on main (failing test or before capture), fix, show it gone; else put `reproduced: no` in the done message and journal.
- outcome.py `on_done`: for a B task that would end fixed (or with a skipped check), a `reproduced: no` line or a journal line like "did not reproduce" / "No before/after" turns the result into `not reproduced`, which keeps the OUTCOME item under Needs you ("landed, but its bug was never reproduced: try it, is the bug gone?"). It never goes to history-only, even with a by-hand skipped check.
- Decision: journal phrases are matched as well as the flag, because in the reported case the agent only wrote it in the journal. Risk: a journal that says "could not reproduce on the old build, then did" would also ask; acceptable (one extra confirm).
- tests/test_bug_reproduce.py covers flag, journal line, F tasks unaffected, brief text.

Next: none.

Review fixes: the `reproduced:` flag now needs the word no/not/false/never (not "now"), and a journal line about the fix ("cannot reproduce after the fix") no longer counts. `journal_entry` (done_writeup.py) reads `<journal>/<date>-<id>-<slug>/notes.md`, the layout the test uses. `is_bug`/`bug_task` are written twice so brief.py and outcome.py need not import each other.

**Not verified**: the whole flow through a real merge to the Needs you list was not run live. It uses the same OUTCOME path as partial results, and that path has its own tests.
