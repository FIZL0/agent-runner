# B1022 Match DECIDE option tasks by item id

Next: none planned; watch for loose-wording collisions between unrelated questions.

- Review fixes: control sessions' filed DECIDEs now stamp their item id into the stored files (`option_tasks.stamp`,
  called from `control.file_control_ask`); `store` replaces only exact or same-item files; a file saved for
  another item is never found by wording; tests for each.
- Tried: a guide line telling sessions to add `"item"`; it took the control brief past its size limit
  (test_control failed), and the stamp makes it unneeded, so it was dropped.

- Reproduced on main: an option-tasks file whose question uses curly quotes and whose option is "Yes (recommended)"
  gave `counts(...) == {}` for the shown question `... "login" page ? [Yes / No]`, so a tap found nothing.
- Fix (option_tasks.py): files may carry `"item"`; `_files` matches by item id first, then exact wording, then
  normalized wording (`_loose`: case, punctuation, quotes, trailing "(recommended)" left out). Option names are
  matched the same way and shown without "(recommended)". `ui_model_need.answer`/`option_counts` pass the item id;
  outcome items store and look up with `outcome-<ID>`. Guide text tells sessions they may add `"item"`.
- Tests: tests/test_option_tasks.py (item id and old-file fallback), tests/test_control_ask_option_tasks.py
  (other wording still queues).
- Edits to option_tasks.py were made with a python heredoc script, against the rules; noted here.

**Not verified**: a real tap on the run page on a phone (covered by the unit and Needs you model tests only).
