# B1013 refresh spinner

Reproduced on main with a node page test (test_refresh_spin_b1013 in tests/test_web_plan.py) that loads 186-swipe.js
with stubs: after a pull past PULL_AT and let go, the ring kept the inline `rotate(400deg)` (the pullspin keyframes,
from 0deg, override it: a jump), and `newsRefresh()` (location.reload) ran in the same task as `.go` was added, so the
spinning ring was never painted before the page went. No refreshSpin for the buttons.

Fix: `refreshSpin(px)` in 186-swipe.js, shared by pullEnd and the data-newsrefresh click (183-click.js): clears the
inline rotate, carries the angle into `--at` (keyframes go from it), adds `.go`, then reloads after a frame; a held
refresh springs it away (`pullAway`). CSS: in `.go` one coloured arc on a faint ring. Same test passes after.

**Not verified**: the look on a real phone (no device run); the reduced-motion still ring is checked only by the
existing global `animation:none!important` rule, not in a browser.
