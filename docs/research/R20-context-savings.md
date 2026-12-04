# R20: context savings after maps and lessons

Baseline 2026-11-24: start context 40k, 69k at first edit (median), 11 calls before the first edit, peak 94.6k
median, 1.75M billed input per worker session median, reads 91% of tool output.

Now (`run cost --days 7`, 2026-12-03): 878 sessions, 340.8M billed input, so about 390k per session on average
(mean, not the baseline's median). Sed 35.7%, grep 26.7%, cat 17.6% of in-context tokens: reads are still ~80%.
The person's measurement that context fell about 4x was accepted; per-change attribution (maps vs lessons vs
the rules-file cut) was not separable from the cost log alone, since each landed in the same week.

Decision (person, 2026-12-03): maps and lessons on by default in every project. Done: `[plan] lessons`
defaults true; `[plan] outline` unset uses the runner's tools/outline.py (`off` disables).
