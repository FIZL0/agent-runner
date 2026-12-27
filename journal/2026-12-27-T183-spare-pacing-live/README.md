# T183 (and T174 again): live (spare) run near the weekly reset

- 2026-12-27 05:00 UTC, inside the last 24 h before the 2026-12-28 02:00 reset. Usage reading: weekly 100%.
- spare.verdict: (False, "weekly usage 100% is at weekly_max 90%"); the runner's own .runner/spare.json says the same.
  So no (spare) task can start this window: there is no unused weekly share to spend, and the pacing count
  (several per login) is 0. The refusal path is correct; the spending path cannot be exercised.
- Nothing changed in code. Both checks blocked with --until date:2027-01-03 (the next window's last 24 h).

**Not verified**: a real (spare) session end to end and a multi-slot (spare) run; both need weekly usage
under weekly_max inside 24 h of the reset, which this week's usage (100%) rules out.
