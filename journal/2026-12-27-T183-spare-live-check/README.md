# T183: live check of spare pacing (F829b) near a weekly reset

Earlier (2026-12-22, wip/T183): weekly 38%, reset 145 h off; verdict refused with default caps, "now" allowed 2 of 2 open. Parked to 2026-12-27.

Now (2026-12-27 05:00Z): reset 2026-12-28T02:00Z, 21 h away, inside the 24 h window. But live weekly usage is 100%,
so verdict() refuses with every setting ("weekly usage 100% is at weekly_max 90%"), with or without a task open: correct,
there is no unused weekly share to spend. pace(62, 21) = 3 vs pace(62, 145) = 1: the count grows as the reset nears, as F829b intends.

**Not verified**: a live multi-slot run with several (spare) tasks open at once: this week's limit is used up,
so no spare task can start before the reset; it needs a week that ends with unused share.
