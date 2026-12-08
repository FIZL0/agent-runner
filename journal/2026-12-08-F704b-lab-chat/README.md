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
- The tap in a real browser (click capture inside the frame): only the server side is tested; the shot shows the pane.
