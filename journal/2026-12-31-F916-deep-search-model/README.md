# F916 Search deeper runs on the cheapest model

- `control_model(n, ask, resume)`: a new session whose first message starts with DEEP_HEAD gets
  `chat_search_deep.DEEP_MODEL` ('haiku'), kept in `<notes>/control<n>.model` so a resume keeps it; any other new
  session on that number removes the file. Keyed on DEEP_HEAD because ui_model_chat.new_control is not in this task's files.
- The search prompt no longer asks for a haiku subagent.
- Tests: test_chat_search_deep (model on start, resume, reuse of the number, argv); test_control passes.

**Not verified**: the harness path (`control_harness.argv`, non-claude providers) does not take the per-session model;
a live Search deeper on a real claude session was not started (would spend a real session).
