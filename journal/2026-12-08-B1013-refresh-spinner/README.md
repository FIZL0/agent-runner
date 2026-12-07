# B1013 pull-to-refresh spinner

- refreshSpin() in 186-swipe.js: one spinner for a pull let go and the Refresh/Reload buttons (183-click.js).
  It clears the ring's inline rotate (pullMove's) before .go so the pullspin keyframes run unfought, stays up
  while location.reload runs, and springs away (pullAway) only when the refresh is held.
- 010-shared.css: .ready/.go ring is a grey track with a coloured arc (was coloured with a transparent arc).
- Reduced motion: the global animation:none rule leaves a still ring.
- Test: test_refresh_spin_b1013 (node, stub DOM).

**Not verified**: on a real phone by touch; no touch device here. Headless screenshot not taken: the spinner only
shows mid-gesture/mid-reload.
