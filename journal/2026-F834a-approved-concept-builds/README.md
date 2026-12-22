# F834a: an approved concept's build does not ask again

Did: `plan_concepts.approve` now adds a note to the build task after the choice ("the person already chose:
build that option now; do not ask again which option to build"), so the build session, which reads that line
in its brief, builds the pick instead of filing a new DECIDE. The build was already unblocked; the gap was the
build session reading "Build the option a person approves" as still open. The choice note stays first, so
`option_tasks._APPROVED` still reads the choice alone (tested).

**Not verified**: that a live build session obeys the note (agent behaviour; nothing runs one here).
F834's skipped check (live `auto_decide.run_round` committing on the main checkout) was not run: it needs a
running loop on a real main checkout, outside this task's files; only read the code, which mirrors
`land.reopen_recheck`.
