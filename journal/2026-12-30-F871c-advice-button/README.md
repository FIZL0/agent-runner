# F871c: the slot advice's button

- device_page.py: advice_button() turns vitals.slot_advice()'s "set slots on X to N" into a button
  ("Use N slots on X") whose tap body is the /act slots action for X; a project set by hand gets a question
  (`ask`) instead of a silent change; not_now()/is_quiet() keep one advice quiet for a week; advice_html() draws it.
- tests/test_device_page.py: test_advice_button (tap sends slots for that project, by hand asks, Not now a week).
- Mistake: I first edited the main checkout by accident; the F871b session committed my device_page.py
  addition into main (ef00f9109) before I noticed. The worktree carries the identical change so the merge is clean;
  the test file in main was restored.

**Not verified**: the Devices card and health overview do not draw the button yet: their page JS and the
snapshot are outside this task's files; filed as a follow-up. Which slots a person set by hand is passed in by the caller.
