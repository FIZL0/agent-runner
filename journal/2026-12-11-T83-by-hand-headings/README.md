# T83: check how the by-hand card's device headings render

Read the page code (F747's skipped check):
- `outcome.card(c, HAND)` gives `checks`: device headings ("iPhone:") mixed in one flat list with the checks, plus `groups`.
- `need_detail.py` (OUTCOME branch) puts `card['checks']` into `steps`.
- `page/010-plan.logic.js` `needBody` renders `steps` as `<ol>` under "What to do".

Result: the device headings render as numbered steps (an `<li>` of the `<ol>` each), as F747 said. F749 (open,
already filed) renders them as headings from `groups`. No code change here.

**Not verified**: none (the check was reading the code, done).
