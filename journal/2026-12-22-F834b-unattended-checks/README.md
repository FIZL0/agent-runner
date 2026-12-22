# F834b

done.py: unattended_by() turns a --by runner skipped check that names an hour-long wait/soak/overnight/T195 into --by person, so it lands on the by-hand list (no Needs you card). Test: tests/test_done_skipped.py passes.

**Not verified**: none beyond the unit test; the pattern is a heuristic and may miss wordings.
