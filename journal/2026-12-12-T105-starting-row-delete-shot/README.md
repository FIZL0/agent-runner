# T105: screenshot of a starting chat row with its delete button (check B1109 skipped)

Did: `make-fixture.js` builds a page from the real `agent_runner/page/*.css` (all of it) and the real
`ic`, `I`, `standRow` and `standDel` from the page's JS, for two rows: one starting (`sending`), one that
did not start (`failed`). Took `run shot` at 390px, light and dark: `starting-row-light.png`,
`starting-row-dark.png`. Both rows show their trash button at the right, text not clipped into it, no
sideways overflow. No code change was needed.

Tried and failed: the first fixture needed `ic` (icons helper) evaluated before `I`.

Fixture choices: `.side` given `open` (closed it slides off screen), and `.crow .del{opacity:1}` forced,
as on a touch screen (`@media (hover:none)`); on a desk the button shows on hover, like every chat row.

**Not verified**: the row in the live run app with a real chat started (the fixture uses the real row
functions and CSS, but not a live outbox); hover reveal on a desk not shot (same rule as other chat rows).
