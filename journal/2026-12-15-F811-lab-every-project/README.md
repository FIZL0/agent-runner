# F811 The lab for every project

- web_lab.here() is now true for agent-runner's own checkout, a project with a lab adapter (lab/adapter.py, adapter.py, or agent-lab's adapters/<name>), or a kept concept page (<notes>/concepts/<ID>.html; one with a <ID>.lab marker comes first).
- start() runs `agent-lab --adapter A --chat --port 0 --no-update`, or `--page P` for a concept page; agent-lab is found on PATH, else installed from ~/repos/agent-lab (uv tool install, or pip --user), else run as `python -m lab` from that checkout. AGENT_LAB env overrides (the test fakes it).
- Test: temp project with only a concept page: /lab/here true, /lab starts the faked agent-lab with --page.
- `plan concept --lab` (writes the .lab marker, card opens /lab) is outside this task's files: filed F812.

**Not verified**
- A real agent-lab with `--page`: that flag comes with agent-lab F30, not in its checkout yet.
- The first-use install (uv tool install) was not run here, so as not to change this machine's installed tools.
