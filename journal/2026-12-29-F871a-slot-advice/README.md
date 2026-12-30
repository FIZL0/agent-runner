# F871a slot advice

Added machine_budget.record/held (a 24h log of what held work; hold() records memory/pressure spells) and vitals.slot_advice (one line per machine: short -> the one change that helps, room only when nothing held and tasks waited, else empty). Tests: short, healthy, idle machine.

**Not verified**
- Not shown on Home or the run page yet; guard kills, swap and waited/idle are not recorded by their callers yet (follow-up).
