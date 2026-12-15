# F764: the run page's lab is agent-lab

Done by hand from a control session, at the person's ask ("our agent lab is broken, list it properly in Tools").

- `agent_runner/web_lab.py`: /lab now starts agent-lab (`python3 -m lab --adapter adapters/agent_runner --chat --port 0`,
  cwd = agent-lab, `AGENT_RUNNER_CHECKOUT` = this checkout), found at `[lab] path` (read from the run's raw settings),
  default `~/repos/agent-lab`. `/lab/here` is true only when agent-lab and its agent-runner adapter are there.
- agent-lab needs its token on every request (the old tools/lab_chat.py did not): the relay fetches `/lab/chat?t=lab`
  and sends the lab its `lab_t` cookie on everything it forwards (it has already checked the run page's own cookie),
  plus agent-lab's `lab_frame` cookie, never the run page's cookies.
- Removed tools/lab.py, tools/lab_chat.py, tests/test_lab*.py, tests/fixtures/lab/ (moved to agent-lab).
- tests/test_web_lab.py: a fake agent-lab folder; the proxy checks from test_lab_proxy.py moved here.
- Checked by hand against the real ~/repos/agent-lab: /lab/here true, chat page 200 (23 KB), /lab/print,
  /lab/chat/lines and the framed run page pass through.

Tried first: forwarding without a token: agent-lab answered 403 'no token'.

`[lab] path` is not added to config.py's DEFAULTS: a new settings table needs settings-page words and checks;
it is read as an optional table. A follow-up can make it a real setting.

**Not verified**
- Through Runner Home on a phone (needs the merged run page restarted).
- The lab chat's agent editing pages: agent-lab's own feature, not exercised here.
