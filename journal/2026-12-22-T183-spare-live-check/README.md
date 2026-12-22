# T183: live check of spare pacing (F829b) near a weekly reset

Read live usage via spare.reading(): weekly 38%, reset 2026-12-28T02:00Z (145 h away), session 6%.
verdict() with live data: default caps -> refused ("weekly resets in 145 h, more than 24 h"), correct;
spare_limit "now" with one open task -> allowed, "2 of 2 open" (pace 2 at 62% left / 145 h = 0.43 %/h), matches F829b's example.

**Not verified**: a live multi-slot run inside the 24 h before the weekly reset; the reset is 6 days off.
Parked with --until date:2026-12-27 to run it then.
