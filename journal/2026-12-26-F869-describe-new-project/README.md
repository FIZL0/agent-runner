# F869 + Project sheet: describe a new project

- SHEETS.addproject now leads with a "Describe your new project" textarea and Plan it; the folder form stays below as "Or add an existing folder".
- Plan it (183-click.js data-plannew) starts the New project chat via quick_ask key=newproject with `words`; ui_model_chat.quick_ask appends the words after new_project.CHAT_TEXT.
- No-projects card and walk-through buttons use data-addproject, so they open the same sheet: no change needed there.
- Test added in test_ui_model_chat.py; test_web_sheet, test_web_walk pass.

**Not verified**: no screenshot of the sheet in a live run app (the sheet needs the running app state; tests cover the folder form's behaviour); the real Claude session start was not run.
