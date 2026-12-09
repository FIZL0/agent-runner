# F709 Lab on the run page

- agent_runner/web_lab.py: /lab (token; sets an HttpOnly SameSite=Strict cookie), /lab/here, /lab/x/<rest> proxied
  (streamed) to tools/lab_chat.py started on demand on 127.0.0.1 with --port 0. The lab page's root addresses are
  rewritten to relative lab/x/..., so it works under Home's /p/<project>/.
- Only when the checkout has tools/lab_chat.py and agent_runner/web.py (agent-runner's own).
- Lab card with an Open link on Devices (labHTML in 150-shared.js, one call in 130-tools.js).
- tests/test_lab_proxy.py: token, page, print, chat lines, tap, /events stream, framed run page, other project.
- Slip: shortened web_lab.py once with a python heredoc instead of the edit tool.

**Not verified**: a real phone through Runner Home's /p/agent-runner/lab (no device here; the relative addresses are
tested only against the run page directly); no screenshot of the Devices card taken.
