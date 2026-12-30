# B1297a: ask and done --blocked DECIDE need answer options

Before (main's code, copied to /tmp/b1297a-main): `tools.cmd_ask(['Which name should the page use?'])` printed
"asked: ..." and returned exit 0, so an ask with no options was parked (as iFizBox B808's was), and
tests/test_ask_options.py failed on main (AttributeError: no `asks.options_refusal`).
`done --blocked "DECIDE: x? [A / B]"` (no recommended) was also accepted on main.

Fix: `asks.options_refusal`: 2 to 4 options, exactly one recommended, from the bracket or the ask file's "options";
a pick sheet or a page link passes; `--own-words` (on `run ask` and `done`) lets a free-text question through.
A CONFIRM/BLOCKED turned into a Yes/No DECIDE by B1282 is exempt (it was not the agent's DECIDE).
Brief's DECIDE paragraph says the rule. After: tests/test_ask_options.py passes (refusal, good ask, the flag).
Updated tests that used options with none recommended (test_done_asks, test_brief_asks) and test_runner's
park test (--own-words, it tests parking not options).

**Not verified**: the full gate here (run by done); a real Needs you card from a refused-then-fixed ask.
