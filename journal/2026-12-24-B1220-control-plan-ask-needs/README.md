# B1220: control session plan ask never reached Needs you

Cause: `chat_question.file_asks` finds a chat's question only from option-tasks files written by a Write/Edit tool
call. `plan ask` stores its file from a Bash call, so that file was never seen; the fallback (B1157) reads DECIDE
lines only when the reply ends on them, so a reworded DECIDE with words after it asked nothing.

Before (main's code): new check `test_plan_ask_bash_b1220` in tests/test_chat_question.py (a Bash `plan ask`, its
"stored …: <path>" result, then a reply ending "DECIDE: <other words> [Retail / Demo]\n\nTell me which.")
FAILED: "1 FAILED: - the stored question asks, as stored".
After the fix: all checks passed.

Fix:
- `file_asks` also reads the files a Bash `plan ask` call stored (from its result's `stored|replaced …: <path>` line),
  so the stored question asks whatever words the reply ends on; a newer ask (after delete or replace) wins.
- `plan ask` prints the name it asked as and `--replace NAME` rewords that ask in place (refused for an unknown name);
  the control guide says so ("never delete its file").

Decision: the "id like c74" is the ask's file name (printed as `asked as <name>`), not a new plan item: the item in
Needs you is the chat's question card, filed into the plan when the session closes, as before.
Not done: an end-of-turn warning when a DECIDE matches no stored ask; with the file read directly the DECIDE wording
no longer matters, so the warning has nothing left to prevent.

**Not verified**: a live control session on the phone (needs a person's chat); covered by the transcript-level test,
which feeds the same `ask`/`chat_needs` path the phone and Needs you read.
