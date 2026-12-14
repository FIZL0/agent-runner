# F713 Needs-you buttons without "(recommended)"

- need_answers: DECIDE labels are the bare name, with `rec: True` on the recommended answer; need_options (chat text) adds the marker back from `rec`.
- 050-home.js project card and 023-question.logic.js questionLabel drop the suffix; the `pri` highlight marks it.
- 070-plan.js optRows reads `a.rec` too (it used to sniff the label); digest.py's recommended answer reads `rec` too.
- Tests updated (ui_model_need, web_home, ui_model_sheet, web_question_long, chat_question_need).

**Not verified**: no screenshot of a live card; the page tests check the rendered HTML (pri class, no suffix, bare value sent).
