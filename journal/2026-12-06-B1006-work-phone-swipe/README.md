# B1006 Work page on a phone: no sideways pan; a swipe moves the chips

Reproduce first:
- Live run page (real snapshot) and the fake wide snapshot of test_web_work_width.py, at a true 390px phone viewport
  (DevTools device metrics, mobile, touch emulation): document 390/390, `.body` 390/390, `.col` at left 0, nothing past
  the right edge. The overflow and the left gutter did **not** reproduce in headless Chromium. `run shot ... --width 390`: `overflow: none`.
- Found on the way: test_web_work_width.py asks for a 375px window, but headless Chromium windows are never narrower
  than 500px, so that check measured at 500px. The new test sets device metrics instead.
- The swipe part: the new tests/test_web_work_swipe.py failed on main (3 FAIL: a swipe left / right moved no chip).

Fix:
- 040-plan.css: the body holding the Work sections clips sideways overflow and takes only vertical pan / pinch.
- 145-work.js: `workSwipe()`: a sideways swipe (>=60px, 2x more sideways than vertical, <800ms, no scroll) on the
  sections steps the chip, by clicking it (opens and scrolls as a tap).
- 186-swipe.js: the drawer's swipe does not start on the work list (outside the brief's files, but otherwise a swipe
  right would open the drawer too).
- STYLE.md rule added. Test: tests/test_web_work_swipe.py (new file rather than test_web_work.py, which has no browser).

reproduced: no (for the sideways overflow; the swipe behaviour was shown missing and is now there).

**Not verified**
- On a real iPhone Safari: no iPhone reachable from this session (ui-15.sh is missing on this machine). The overflow
  clip is a guard against whatever widens the page there, not a confirmed root cause.

Next: if the person still sees a sideways pan on the iPhone, capture the page's element widths there (Safari Web Inspector).
