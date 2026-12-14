# B1098 An answered Needs you question card stays listed

## What happened (c234)
Chat c234 asked "Should agent-runner merge a research task's text-only (.md) edits without asking…?" at 10:19 by
writing an option-tasks file (`research-docs-merge.json`, "Yes" storing one task). It is never filed in the plan
(B1076: a chat's question is read from the chat, shown as a Needs you card). At 11:40 the person said they had
answered it long ago and it was still there (screenshot uploads/20261211-114001-image.png); a tap at 11:40:43 then
went to the chat as words, and the session found the file gone (`rm: … No such file`).

## Cause
`asks.drop_option_tasks` runs whenever any item settles (`clear_ask`). It drops the stored tasks of every question
no plan DECIDE asks, once 10 minutes old. A chat's own question is never a plan DECIDE, so its file was deleted
10 minutes after asking, at the next settle. The card stays (it is read from the Write in the transcript), but a tap
on its option queues nothing ("Nothing to queue (queued already?)") and the card is never settled.

## Fix
A file stored with no item id (a chat's own question) is kept for 7 days (`CHAT_QUESTION_KEEP`) instead of the
10-minute grace; files stamped with a filed item keep the old rule.

## Reproduced
Test `answered_chat_card_b1098` in tests/test_option_tasks.py: before the fix (main's asks.py)
- FAIL its stored tasks stay while the chat's question waits
- FAIL the button queues its task: got (False, [])
- FAIL answered with the button: settled, gone from Needs you (the card still listed)
After: all ok, and the typed-words answer case passes too. Suites test_ui_model_need, test_chat_question_need,
test_web_question pass.

## Not verified
- The person's first, earlier answer left no trace in the run's logs (acts-once has only the 11:40:43 send for
  c234), so which tap it was cannot be told. If it was on the Needs you card's button (5 s hold with Undo, sent as
  words), a page put away inside the hold could lose it; that path was not changed or checked on a phone (no device
  session here).
