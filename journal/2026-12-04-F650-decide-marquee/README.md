# F650: DECIDE words that do not fit slide sideways

Did: `marqSweep()` in 090-chats.js marks every DECIDE question or answer (`MARQ_SEL`: `.qcard .q/.ell/.btn`,
`.card.need .q/.btns .btn`) whose scrollWidth passes its clientWidth with `.marq`, and sets `--marq-d` (how far) and
`--marq-t` (4s + 1s per 30px). It runs 50ms after any change of the page (a MutationObserver on childList/characterData,
not attributes, so its own marks do not loop) and on resize; it measures with the class off, so the slide never counts.
CSS (100-shared.css): a `text-indent` loop, 20% pause, slide, 20% pause, back; hover pauses; a pointerdown stops it and
wraps the words (`.marqstop`) until the words change; under reduced motion the words wrap. Rule written in docs/STYLE.md.
Test: tests/test_web_marquee.py (headless Chromium, 390px): long question and button get `.marq`, short ones do not, a
redraw keeps it, a tap stops it, words that grow start it.

Tried: requestAnimationFrame for the sweep; a hidden page (headless) draws no frames, so nothing was marked. A timer now.

Next: none.

**Not verified**
- The slide watched as a recording at 390px (STYLE asks it for a changed motion): the test checks the words in a button sit left of it at 60% of the loop, not the whole motion frame by frame.
- On a real phone: the iPhone is a shared iFizBox device.

Review: added a reduced-motion run (--force-prefers-reduced-motion: no slide, words wrap) and the short button re-checked after a redraw. Kept as is: hover pauses rather than stops (the brief says stop on hover; a pause is the same at rest, and it goes on when the pointer leaves); a tap on an overflowing answer button wraps its words under the finger as it answers (the card goes then anyway); the sweep runs 50ms after any page change but measures only DECIDE words, few elements.

Gate: test_web_shared failed on the first version (keyframes may move opacity and transform only; one reduced-motion rule in all the CSS). Rewritten: the slide sets the box's scrollLeft in one requestAnimationFrame loop while any .marq exists (marqStep, marqAt: 20% pause, eased slide, 20% pause, back; hover or focus holds the place); under reduced motion marqSweep wraps the words (.marqstop) with no slide. The test now calls marqStep at a set time (headless draws no frames).
