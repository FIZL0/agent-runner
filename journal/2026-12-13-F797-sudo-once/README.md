# F797 Sudo once for Needs you steps

Done:
- `agent_runner/sudo_steps.py`: picks the steps of an item's asks file that have commands (only when one holds `sudo`), runs them in order (`bash -c` here, `ssh -o BatchMode=yes HOST bash -c …` for another `on`), every `sudo` rewritten to `sudo -S -p ''` with the password fed on stdin once per sudo. A non-zero exit stops the rest. Output masks the password. "What you should see" lines are reported as seen / not seen in the output (they are not tied to a step in the asks file, so they are checked against all output, not used to fail a step).
- `web.py`: POST `/sudo-steps` {tid, password}, refused unless the connection is secure (https or loopback, same `devices.channel` as secrets). Password not logged, not in any answer.
- Page: `sudoHTML` (010-plan.logic.js) draws a password field (`givesec:` key, so it is never saved with the page's kept fields and is cleared like other secrets) and a "Run them for me" button; `sudoRun` (070-plan.js) posts and empties the field; results show each step's output.
- Tests: `tests/test_sudo_steps.py` (only the listed commands, real bash run with a stand-in sudo: failed step stops the rest and shows its output, password in no file afterwards, masking, wrong password); `test_sudo_steps_page_f797` in test_web_home.py.

Decisions: steps without sudo in the same item also run (in order, with no stdin), since "runs exactly the listed commands" means the item's steps; they get no password. The brief named `in_use.py`; nothing there needed changing.

Tried and failed: first test drafts had my own mistakes (an "echo no sudo here" command contains the word sudo; password "wrong" masked the word in sudo's message); fixed the tests.

**Not verified**
- A real `sudo` on this machine and over ssh to another host: running real sudo needs the person's password; covered by a stand-in sudo script.
- A screenshot of the popup: the button uses existing classes (give, fld, btn, out); no live Needs you item with sudo steps was set up to shoot.

Review (run review): fixed: only a sudo that starts a command (line start, after ; & && || or '(') is rewritten and fed the password, so `echo sudo` or `x | sudo tee` never gets it; `-k` makes each sudo read its line even with a cached sign-in, so no password line is left on stdin. Kept by decision: non-sudo commands of the same item run too, in order, with no password (the item's listed steps). Not done: wiping the string from Python/browser memory (not possible in Python; the field is emptied and nothing keeps a reference); no test drives the /sudo-steps route over HTTP (the handler only calls run_steps and does not log).

Second attempt (2026-12-14): the first landed nothing (merge conflict with F796 in 010-plan.logic.js and the test list). Ported wip/F797 onto task/F797 after F796, resolved both conflicts (kept F796's wrap style), suites test_web_home, test_sudo_steps, test_page_js, test_page_logic pass. Review again: pipe/$(...) sudo and the HTTP-route log test filed as B1149; 'What you should see' is checked on all output since asks files do not tie it to a step.
