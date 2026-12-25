# B1236 solid dock panels over a session

Why B1219's check missed it: it only asserted the panels were *not* solid and that lines showed through; it never
asked whether the panel text stayed readable over busy lines, so the reported bug was exactly what it asserted.

Before (main CSS, updated test): tests/test_web_chat_see_through.py fails 3 checks: message box, chip/key, Tasks panel
"is solid, no blur" FAILED (alpha 0.72, blur 12px).
After: .box/.tcard/.qcard/.schips .chip/.keys .tool are var(--surface), backdrop-filter none; .dock and .slimground
stay transparent (the dock check alpha<1 still passes). Suite: 0 failures.

**Not verified**: none.
