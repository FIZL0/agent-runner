# F799 by-hand checks go stale and pile up

- settle_hand drops a by-hand check whose words wait on a task now done (until/after/lands ... F31).
- Past [run] by_hand_max (default 10, setting words added) one low T triage task is queued; the list shows empty until it lands.
- Test: tests/test_outcome_triage.py test_stale_and_triage (the brief named test_outcome.py; its files list names test_outcome_triage.py, used that).

**Not verified**: none.
