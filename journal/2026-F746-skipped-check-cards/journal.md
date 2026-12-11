# F746: skipped-check cards have plain titles, no Fix it

- outcome.py: `check_only` (result 'check skipped', a check, no leftover) gives buttons It is fine / Queue a task to check it; no Fix it. Its Needs you title (and the card's 'title') is `Check: <the check>`.
- Queue a task to check it queues a T task after the source task (`check_argv`), on its files.
- Test: tests/test_outcome_actions.py test_check_only_card.

**Not verified**: the page look of the new title on a phone; the title travels in the same Needs you slot as before, so no page change was made.
