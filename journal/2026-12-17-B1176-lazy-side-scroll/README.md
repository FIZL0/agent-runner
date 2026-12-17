# B1176 Lazyrunner sidebar rows turn into empty boxes when it scrolls

The screenshot shows the sidebar's content moved to the left: the rows' labels are out of sight on the left, and only a badge's right edge (`/5`, `6`) shows. The sidebar (`.side`) uses `overflow:hidden auto`. `overflow-x:hidden` still lets a script scroll it sideways, and j/k's `scrollIntoView` does exactly that once any child is wider than the sidebar.

## Check
New test `test_side_no_sideways_scroll` in tests/test_lazy.py runs headless Chromium at 1280 px in the lazy layout. It adds a row wider than the sidebar, calls scrollIntoView on every row, then sets `scrollLeft=300`. The sidebar's scrollLeft must stay 0.
- On main, before the fix: `FAIL B1176: the sidebar never scrolls sideways ... got 300 want 0`.
- After the fix: passes, and the whole tests/test_lazy.py passes.

## Fix
189-lazy.css: `:root.lazy .sidein{overflow-x:clip;min-width:0}`. Nothing inside the sidebar can be wider than the sidebar now, so it has nothing to scroll sideways. The brief named 189-lazybar.js, but the fix belongs in the lazy CSS. The F473 "hides no panel" check now lets `overflow-x:clip` through, since it hides no row.

## Tried and failed
- A capture-phase scroll listener in 189-lazybar.js that put scrollLeft back to 0. The test still saw 300: in headless virtual time the scroll event never fired. I removed it.

## Not verified
- I did not find which real row is too wide in the person's data. The test makes the overflow with a wide row it adds itself. The CSS fix covers any cause.
