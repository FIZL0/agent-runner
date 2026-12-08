# F704b lab chat

Did: tools/lab_chat.py wraps tools/lab.py with a chat pane at /lab/chat. "tap" then a tap on the page posts the
element's selector path, text, box and the frame width; the line goes in the chat and in the agent's next prompt.
Send runs `claude -p --permission-mode acceptEdits` in a lab worktree (git worktree on a lab/<stamp> branch under
.runner/lab/); the lab serves that worktree's page files, so its edits reload the page. Keep it commits the change
on the lab branch, saves a patch under .runner/lab/, and files an F task (`run plan add F`) naming the patch and the
changed files. tests/test_lab_chat.py checks all three with a stand-in agent and plan command.
Looked at /lab/chat at 1280 wide with `run shot`: frame left, chat right, no overflow.

**Not verified**
- A real `claude -p` turn in the lab worktree: costs a session; the test uses a stand-in agent.
- The tap in a real browser: checked by hand with headless chromium over CDP (a node script in /tmp, not kept): a
  real mouse press on the page's ask box gave `Tapped div#body > div.col > form.box "to a new chat" at 16,198
  358x91, page width 390px` in the chat. Not in the gate (it needs chromium).

Review fixes: a message sent while the agent works is queued for the next turn; taps made during a turn are kept;
Keep it lists changed files one by one (new folders, renames). Kept as is: the lab serves the main checkout's page
until the first message makes the lab worktree (they are the same until then); the patch path is on this machine,
where the runner runs.
