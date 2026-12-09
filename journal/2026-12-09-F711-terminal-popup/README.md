# F711 Tools terminal as the shared popup (concept K50, option A)

Did:
- Font: `tools_terminal.NERD_FONT` had quoted names; reaching ttyd they broke the list and xterm drew a spaced serif.
  Reproduced with ttyd + headless chromium (spaced serif letters), then with the unquoted list ending in `monospace`
  (JetBrains Mono, even cells). `ar-box` (a face only the session page has) is left out. FIT_HEAD now remeasures the
  cells (fontFamily set and set back) when fonts finish loading, then refits.
- Desk (container >= 760px): the terminal sheet is a rounded box at 4% inset of the app (92%), max 1400px, over the
  scrim, and grows in with `popgrow`; the concept full page's `.cfbox` grows with the same keyframe (`.cfpage .cfbox`). Both
  grow from the point of the press (`POP_AT` set in the click handler, `popFrom()` in 140-plan.js).
- Phone: unchanged full-screen sheet sliding up.
- Key bar hidden unless a pointer is coarse (`@media not (any-pointer:coarse)`).
- Tests: tests/test_tools_terminal.py runs the page at 1280x800 too (popup box, animation, key bar hidden).
  Screenshot of the desk popup looked at (/tmp, fallback box without ttyd).

Left out on purpose: the close animation back into the button (closing is instant), and moving End into a tab menu on
the phone; reduced motion drops the animation entirely (the page's global rule) instead of a fade.

**Not verified**
- On a real phone: the key bar shows with touch (headless chromium reports no coarse pointer). Needs a touch device.
- The grow animation's look in motion: headless virtual time does not advance CSS animations; only its name is checked.
