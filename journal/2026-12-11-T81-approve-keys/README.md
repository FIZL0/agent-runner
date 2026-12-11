# T81: run the check "run page Approve sends keys" (F733e)

Checked by reading the path the run page's Approve takes: Needs you button "Approve" on a PITCH row goes to
`ui_model_actions.answer_argv`, which returns `['pitch', 'approve', ID]` with no change keys. `pitch approve` with
no keys approves every waiting change of the pitch, including ones that joined after the page was drawn.
So the check FAILS: only the command page (pitch.page_html's `_answers`) names keys; the run page button does not.
The fix lives in ui_model_actions.py and the page, outside this task's files: filed as B1107.

**Not verified**: did not click the button in a live run page; the code path is a single direct return, read instead.
