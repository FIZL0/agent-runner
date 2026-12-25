# F840a question rules

Did: new `agent_runner/ask_rules.py` (headline: plain words, no code words, DECIDE under 120 chars; options: none,
padding like 'Not now', repeats, trade-off with only one of plus/minus, recommended not first or with no why).
`done --blocked` and `plan ask` refuse with the reasons plus one good and one bad example. Ready items show two
buttons (Looks good, Change it; `plan shelve` still works when typed). A skipped-check outcome card shows two
buttons (It is fine, Queue a task to check it). Slot brief's DECIDE paragraph now states the rules with a good and
a bad example. Tests: tests/test_ask_rules.py; updated test_done_asks, test_brief_asks to give DECIDE options.

Decisions: the 120-char limit applies to DECIDE headlines with no ask file; CONFIRM/BLOCKED length stays B795's 200
(their tests pin that boundary, and BLOCKED names the failed command after the headline). 'Leave it' is not padding
(it is often a real choice). A single option is allowed (plan ask uses one-option asks). The headline ends at the
first bracket, link, '; ' or '. ', so detail after it is allowed.

Tried and failed: first version refused long CONFIRM lines with ask files and one-option plan asks; relaxed.

Not verified: model-need cards (model_check.py) carry no fixed option set I could find, left as is; the whole gate
was not run here (the related suites were: done, done_asks, brief*, option_tasks, outcome*, control_ask, watcher).
