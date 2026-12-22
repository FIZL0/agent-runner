# F797 Sudo once for Needs you steps

Done:
- `agent_runner/sudo_steps.py`: picks the steps of an item's asks file that have commands (only when one holds `sudo`), runs them in order (`bash -c` here, `ssh -o BatchMode=yes HOST bash -c …` for another `on`), every `sudo` rewritten to `sudo -k -A` with an askpass helper reading the password from fd 3 (not `sudo -S`: stdin would let other commands read it). A non-zero exit stops the rest. Output masks the password. "What you should see" lines are reported as seen / not seen in the output (they are not tied to a step in the asks file, so they are checked against all output, not used to fail a step).
- `web.py`: POST `/sudo-steps` {tid, password}, refused unless the connection is secure (https or loopback, same `devices.channel` as secrets). Password not logged, not in any answer.
- Page: `sudoHTML` (010-plan.logic.js) draws a password field (`givesec:` key, so it is never saved with the page's kept fields and is cleared like other secrets) and a "Run them for me" button; `sudoRun` (070-plan.js) posts and empties the field; results show each step's output.
- Tests: `tests/test_sudo_steps.py` (only the listed commands, real bash run with a stand-in sudo: failed step stops the rest and shows its output, password in no file afterwards, masking, wrong password); `test_sudo_steps_page_f797` in test_web_home.py.

Decisions: steps without sudo in the same item also run (in order, with no stdin), since "runs exactly the listed commands" means the item's steps; they get no password. The brief named `in_use.py`; nothing there needed changing.

Tried and failed: first test drafts had my own mistakes (an "echo no sudo here" command contains the word sudo; password "wrong" masked the word in sudo's message); fixed the tests.

**Not verified**
- A real `sudo` on this machine and over ssh to another host: running real sudo needs the person's password; covered by a stand-in sudo script.
- A screenshot of the popup: the button uses existing classes (give, fld, btn, out); no live Needs you item with sudo steps was set up to shoot.

Review (run review): fixed: only a sudo that starts a command (line start, after ; & && || or '(') is rewritten and fed the password, so `echo sudo` or `x | sudo tee` never gets it; `-k` makes each sudo read its line even with a cached sign-in, so no password line is left on stdin. Kept by decision: non-sudo commands of the same item run too, in order, with no password (the item's listed steps). Not done: wiping the string from Python/browser memory (not possible in Python; the field is emptied and nothing keeps a reference); no test drives the /sudo-steps route over HTTP (the handler only calls run_steps and does not log).

Third attempt: wip/F797-2 ported onto current main (conflicts with F807 stepRun in 010-plan.logic.js, export list and test list resolved); test_sudo_steps, test_web_home, test_page_js, test_page_logic pass.
- Review (3rd): the password lines on stdin could be read by a non-sudo command of the step or by the command sudo runs (`sudo tee`). Fixed: sudo now runs as `sudo -k -A` with a throw-away askpass helper reading fd 3; the step's stdin is /dev/null. Test added. HTTP-route log test filed as T182. 'What you should see' stays checked on all output (asks files do not tie it to a step).

**Not verified**: a real sudo and a real ssh host (needs the person's password); covered by a stand-in sudo.

Fourth attempt (s2): brought the F797 files and hunks of wip/F797-4 onto current main (that wip also held stale reversions of other tasks, left out); sudo_steps, web_home, page_js, page_logic pass.
- Review (4th): a sudo after a pipe or ! now gets the password too (askpass reads fd 3, so this is safe); journal fixed to say -k -A, not -S.
