# R20: context savings, a week after C48, D8 and F414

Measured 2026-12-03 over worker transcripts with edits (`~/.claude/projects` for the slots, merge and harness sessions), plus `run cost --days 7`.

| metric (median) | 2026-11-24 baseline | now (last 7 days, 439 sessions) |
|---|---|---|
| start context | 40k | 8.7k |
| context at first edit | 69k | 20.7k |
| calls before first edit | 11 | 6 |
| peak context | 94.6k | 30.0k |
| billed input per session | 1.75M | 0.45M |

`run cost --days 7`: 931 sessions, ~371.5M input tokens billed. Reads are still the bulk of it: sed 36%, grep 26%, cat 18% of billed input (about 80% together); `read` is only 0.7%.

## Caveats
- My script counts input + cache read + cache creation per assistant turn; the baseline's exact definition was not kept. The size of the drop (4-5x on every metric) is too big to be a definition difference alone, but treat the numbers as indicative.
- Only 19 retained sessions are older than 7 days, so a same-method before/after comparison is not possible: transcripts from before the changes were mostly pruned. Those 19 give start 8.9k, first edit 22k, peak 43.7k, billed 0.70M, which is a weak sign that the drop is largely in the baseline's own method.
- Sessions that never edit (reviews, research) are excluded.

## Which change did what
Not separable from this data: C48, D8 (short AGENTS.md) and F414 (lessons asked only when something went wrong) landed within days of each other (last on 2026-11-26), and no session ran between them in isolation. Expected by design: D8 cuts start context, C48 cuts calls before first edit, F414 cuts lesson text read in every session.

## What is left
The wasteful part is shell reads (sed/grep/cat ~80% of billed input) rather than the `read` tool. Queued follow-up: see below.

## Decision
Whether maps and lessons go on by default in every project: asked of the person (DECIDE) in the commit's block.
