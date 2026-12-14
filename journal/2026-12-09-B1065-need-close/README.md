# B1065 Needs you expanded card closing

- New test tests/test_web_need_close.py (headless Chromium, 390 and 1280px): open, Esc, reopen, Close, reopen, Esc, reopen, click outside.
- Before the fix: Esc and Close closed and stayed closed; a click outside the card did nothing (outsideCloses/outsideStays FAILED at both widths).
- Fix: 150-shared.js click listener closes the in-place card at a click in the main column outside it (not on another card's opener).
- The "pops back open" after Esc did not reproduce with synthetic events.

**Not verified**: the pop-back-after-Esc on a real browser with real keys/mouse; synthetic events in headless Chromium did not show it.
