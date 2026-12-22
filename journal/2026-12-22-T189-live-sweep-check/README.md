# T189: live check of the Needs-you review sweep

Looked for live evidence: no project under ~/repos has a need-review.jsonl and no run.log holds a
"Needs-you review:" line, so Runner Home has not run a sweep yet (likely not restarted since F830b).
Did not start a sweep by hand: it would close and reword real asks in every project with the real
model, a change to other projects' Needs you that the person did not ask this task to make.

**Not verified**: Needs you shrinking after one real sweep; needs Runner Home restarted and one
SWEEP_EVERY interval to pass, then compare Needs you counts and the Filtered by the review fold.
