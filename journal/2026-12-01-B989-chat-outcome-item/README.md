# B989 Chat on an outcome Needs you item

- need_chat and need_why now take any id need_label knows (outcome-, pr-, ready, pitch, tool) through new `need_id_ok`; an empty id is still refused (need_label('') was truthy via P._ask, caught by test_part_of_part_b199).
- task_text left task-id only: `plan <id>` prints tasks, not outcome/PR items, so widening it would only change the error.
- Test test_chat_outcome_b989 mocks need_label/needs_rows/new_control.

**Not verified**: a real tap on Chat in the run app for a live outcome item (no live outcome item here); covered by the unit test.
