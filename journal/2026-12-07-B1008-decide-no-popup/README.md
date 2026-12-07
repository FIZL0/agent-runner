# B1008: a control session's DECIDE showed no Needs you item

Next: if the person sees it again, look in that project's `.runner/option-tasks/` for a `.queued` file beside the question's file, and in `.runner/c5.queued-lines.json`.

## What I did
- Fed the exact answer text and its option-tasks file through every step (`chat_question.ask`, Home's `chat_needs` row, `file_control_ask` and the filed item's buttons): all of it works on main. The plain case does not reproduce (tests/test_control_ask_option_tasks.py, test_card and test_filed).
- Found one path on main that hides exactly this: the session writes the option-tasks file under a name it used before (`starter-sizes.json`). A tap on the earlier question left `starter-sizes.queued`, and `queued_already` / `stored` took that old claim as a tap of the new question. So the Home row and the chat card were dropped (`tapped`), and the buttons queued nothing. test_old_claim fails on main (4 checks) and passes after the fix.
- Fix: `option_tasks._claimed`: a claim counts only when it is no older than the question's file; `queue` removes a stale claim before it claims.

## Not verified
- That this is what happened on omarchy-desktop: that host's `.runner` is not on this machine, so I could not check for a leftover `.queued` file. reproduced: no (for the exact report).
- The "later DECIDE with no option-tasks file" also missing is not explained by this fix. Other things that hide a chat's row on main: B983 `queue_answered` (a queued line in `c5.queued-lines.json` from a tap at or after the chat's last activity), and `control_verdict` never files the question of a session the person renamed ("README: name opentennis" may count as renamed). I could not check either without that host's data.

## Review
- Push not tested: the push is sent from the same Needs you rows; I found no separate cause there, and did not add a push test.
- A renamed session's DECIDE is never filed (`control_verdict` keeps it), but its Home row and chat card still show (`chat_needs` does not check the name), so that does not explain a missing popup.
- Left as is: a session that rewrites the same question's file after a tap makes the claim older, so a second tap could queue again; and two taps at the same instant on a stale claim could race. Both are narrow; a session rewriting the file is re-asking.
