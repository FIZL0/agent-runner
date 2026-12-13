# T103: run F768's skipped live check of the merge health watcher

Fresh on today's main (wip branches not reused, as the person said).

What the live run showed (.runner/run.log, the stamp in the config dir):
- The tick runs every 6h and checks runs (2026-12-12 06:26 … 2026-12-13 06:27), finding 1-4 things off each time.
- It never filed a Needs you item: no "asked under Needs you" line ever, stamp `item: ""`.
  Cause: R33 (the item) was filed 2026-12-12 06:19 by a check outside the run loop, so the loop's stamp never knew it;
  each tick then called `plan add` with the same words, which refuses a word-for-word twin of an open task → ''.
- Publishing to claude.ai: the report is the local copy `/concept/merge-health`; run.log says "no claude.ai page
  without Claude Code": the feed model here runs on the harness (F406e), so no claude.ai page by design, not a bug here.

Fix: `waiting_item()` finds an open item by its words in plan/TODO.md; run_check takes it before filing a new one.
Test added; checked against the real plan: finds R33.

**Not verified**
- A real claude.ai publish of the report: this machine's feed model is on the harness, which cannot publish there.
- The next real tick recording R33 in the stamp: needs the run to pick up this code after merge (6h period).
