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
The wasteful part is shell reads (sed/grep/cat ~80% of billed input) rather than the `read` tool. Queued follow-up (C77): steer workers to cheaper reads.

Steering rules for worker sessions:
- Find first, read second: `grep -n` for the symbol, then read only that range (`read` with offset and limit, or `sed -n 'A,Bp'` of at most ~80 lines).
- Use the "Where things are" map in AGENTS.md to pick the module; do not `cat` a whole module or list a directory to find it.
- Never `cat` a file over ~200 lines; never re-read a range that has not changed.
- Narrow grep with `-m`, a path and `-l` first; do not grep the whole repo for a common word.
- Prefer the `read` tool (0.7% of billed input) for ranges: its output is bounded and numbered.
- Re-measure with `run cost --days 7` after a week; target is sed+grep+cat well under 80%.

## Decision
Whether maps and lessons go on by default in every project: asked of the person (DECIDE) in the commit's block.
