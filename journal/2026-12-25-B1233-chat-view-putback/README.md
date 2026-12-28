# B1233: a control chat showed the whole terminal instead of the chat view

Reported: the D3 chat (c15) showed Claude Code's whole screen ('❯ done', '[PONYTAIL]', 'bypass permissions on',
'Churned for 11s') instead of the chat view.

## Finding the chat

Not on this machine: `agent-runner hosts` lists projects on omarchy-desktop; `grep -l PONYTAIL` there found the
comeover project, whose `control15.title` is "comeover · D3 · comeover.party tunnel". Copied its `control15.log` (the
session's raw terminal output) and read the frames around the report.

## Cause

The log shows: the chat asks 'Reply "done" once …'; the person's "done" is sent (drawn as a sent prompt, the session
starts "Whatchamacalliting…", "Running 1 shell command…"); then the screen goes back to before it, with `❯ done` in
the session's input: the session was stopped before it answered, and Claude Code puts such a prompt back in its input
(session_now.force_send's docstring says the same). The page (`090-chats.js` feedSee) shows the whole terminal, prompt
and the lines under it, whenever the input holds words (`all=!foot||!!foot.text||foot.bash`), which is meant for words
a person types into the terminal. So the chat fell back to the terminal view for good, until the words left the input.
The session and transcript were found fine (the job's look is `custom:agent-runner`, the prompt is parsed).

## Before (main)

Node on main's `020-chats.logic.js` with the reported screen's last lines:

    foot.text= done  whole terminal shown (090-chats.js feedSee all)= true

and `tests/test_chat_putback.py` run in a detached worktree of main: FAIL "a sent message put back in the input keeps the
chat view (no whole terminal)" (got None: main has no such rule; its rule is the `all=` line above, true here).

## Fix

- `page/098-chatputback.logic.js`: `feedPutBack` (the input's words are one of the chat's last 3 sent messages),
  `feedAll` (the whole terminal only with no prompt found, a shell command, or words typed there), `feedPutBackHTML`
  (the put-back words as a bubble "Not sent: the session was stopped before it answered…" with Send again, which presses
  Enter in the session).
- `090-chats.js`: feedSee uses `feedAll`; `feedQueued` (B1211's place above the dock) shows the put-back bubble first;
  a change of words-in-input redraws.

## After

`python3 tests/test_chat_putback.py`: all checks pass, on the reported screen. test_feed, test_web_chat_slim_scroll,
test_web_shared, test_web_chats_box, test_web_chats_harness pass.

## Not verified

- Who stopped the session (the person's Stop, Esc, or something else): the log does not say. The fix covers the result
  whatever stopped it.
- The live look in a browser on a real stopped chat: needs a Claude Code session stopped before its answer; the logic
  test uses the real screen's lines instead.
