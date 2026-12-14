# F791 left-behind outcomes are a log line
- outcome_triage.settle: an outcome that is fixed with only a leftover (no checks, by-hand, next) moves it to `left_behind`, logs a run-log line, and is closed into outcome-history (no Needs-you card).
- Decided: every leftover-only outcome is handled this way (the brief's examples are all of this kind); no end-time tracking, since it closes at once. No "Handled for you" status line exists in the code yet: the run-log line and the history record stand in.
- Test: test_outcome_triage test_left_behind; test_backlog's F4 expectation updated.

**Not verified**: the full gate (run by done).
