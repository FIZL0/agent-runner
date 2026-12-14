# T103: live merge health check

- Real Needs you item: R33 ("Merge health: answer which recommended change to queue") is open in the plan,
  blocked on a DECIDE with option buttons. Filing a real item works.
- An earlier live tick found the stamp with `item: ""`, tried to file again, and `plan add` refused the twin of R33
  silently. Fixed: `open_item()` adopts an open Merge health item from the plan before filing; test added
  (and checked against the real TODO.md line of R33).
- This try: redone on fresh main (earlier wip branches failed on main's test_control and merge conflicts);
  only the code and test change was re-applied. test_merge_health passes.

**Not verified**: publishing to claude.ai: this machine's runner cannot publish there (publish-page says no
claude.ai page without Claude Code); the run page copy of the report is used instead, as designed.
