# B1041: a plain web link on a DECIDE is no options page

- Reproduced: on main, `chat_question.ask_of` turned any link after a DECIDE's bracket (a GitHub URL too) into the
  question's `page`, and the question card (`questionOptionsHTML` -> `conceptQuestionHTML`) drew "Open the options page".
  The new test `test_plain_link_no_options_page_b1041` failed on main ("a github.com link is no options page").
- The Needs you card itself (needs_rows) was fine: its frame only comes from a local copy; it shows a generic Open.
- Fix: `ui_model_need.options_page(url)`: claude.ai links, the run's /concept/<ID>, or one with a local copy.
  ask_of keeps only those as `page`; a plain link goes in `link`, drawn as "Open the link" (a plain link).
- Decision: claude.ai links of any path count as a published page (an existing test uses https://claude.ai/x).
- Note: the brief named ui_model_need.py; the cause was in chat_question.py and 024-questionchat.logic.js, changed too.

**Not verified**: no screenshot of the live card; the render was checked with node in the test instead.
