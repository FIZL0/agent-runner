# T103: live merge health check

- Real Needs you item: R33 ("Merge health: answer which recommended change to queue") is open in the main plan,
  blocked on a DECIDE with option buttons (filed 06:19 when F768 landed). That part works.
- Live tick at 06:26 (run.log): 9 runs checked, 4 things off, report /concept/merge-health, but the stamp
  (~/.config/agent-runner/merge_health.json) had `item: ""`, so it tried to file again; `plan add` refused the
  word-for-word twin of R33 and the tick said nothing. No duplicate, but only by luck. Fixed: `open_item()` adopts
  an open Merge health item from the plan before filing; test added.
- claude.ai publishing: `run publish-page` here says "no claude.ai page without Claude Code"; the page falls back
  to the run page copy, as designed. Dry run report: 9 runs, same 4 findings.

**Not verified**: publishing to claude.ai: this machine's runner cannot publish there (no Claude Code to publish
with, per publish-page's own message); the run page copy works.

- Retry (this session): carried the wip/T103 change over; test_merge_health passes. The earlier gate failure was test_control ("wording is still carried inline", prompt size), which fails here too and does not touch merge_health.
- Mistake: first commit landed in the main checkout by a wrong cd; undone with a soft reset there (only these 3 files), redone here.
- Third try: test_control now passes on main (B1123 fixed); same change carried over, test_merge_health passes.
- Fourth try: re-applied only the code diff onto fresh main (last park was a merge conflict in plan/CHANGELOG); test passes. Again a wrong cd committed the journal in the main checkout; undone there with a soft reset of that one commit.
