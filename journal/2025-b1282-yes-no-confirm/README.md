# B1282: a question filed as a CONFIRM/BLOCKED gets Yes/No buttons

Before (main): `R.yes_no_decide` does not exist, so the new checks in tests/test_ask_rules.py fail on main
(AttributeError); and on main `done --blocked 'CONFIRM: Should I use your link?'` keeps the CONFIRM label, whose
card offers Done/Chat/Drop (need_detail only takes bracket options for DECIDE).

Fix: `ask_rules.yes_no_decide` rewrites a CONFIRM/BLOCKED whose headline ends in '?' or starts 'Should/Can/Do… I/we'
to `DECIDE: <question>? [Yes / No]<rest>` (an existing bracket is kept); `done` applies it at block time and says so.
After: tests pass, and `need_detail.decide_options` on the line gives Yes and No buttons.

**Not verified**: a real run page screenshot of the card (checked via decide_options, the card's option source).
