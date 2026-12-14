# B1058 Work tab chips: Done and On hold, Up next scroll

- Before: new test `test_phone_chips` (tests/test_web_work_upnext.py, headless Chromium at 390px, 5 slots, 12 queued,
  8 landed) failed on main: chips were only `now, upnext`; Done/On hold had no chip. The Up next chip itself
  *passed* on main in this harness (its section was shown and in view), so that half of the report was not reproduced.
- Fix (145-work.js): Done and On hold chips (WORK_RAIL_JUMP) scroll to the rail boxes (work-sidelanded /
  work-sideparked), opening their fold; they keep the shown section (S.workPage) instead of paging; the scroll spy
  marks them too.
- After: the same test passes, all four chips scroll their section into view.

**Not verified**: the Up next tap on the person's real iPhone (not reproduced here in Chromium phone emulation; the
cause on the device is unknown).
