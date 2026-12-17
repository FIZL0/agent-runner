# B1172 Lab picks the lab core as agent-lab's adapter

Obvious: `web_lab.adapter()` tried `<root>/lab/adapter.py` first, and in agent-lab's checkout that file is the lab core (Adapter base class), so agent-lab could not load it.

- Before (main code): new test in tests/test_web_lab.py failed:
  `FAIL agent-lab checkout picks adapters/agent_lab: .../agent-lab/lab/adapter.py != .../agent-lab/adapters/agent_lab/adapter.py`
- Fix: the project's own `adapters/<name>/adapter.py` is tried first. After: suite passes, 0 FAIL.
- Real checkout has ~/repos/agent-lab/adapters/agent_lab/adapter.py, so it is picked.

**Not verified**: clicking Lab on agent-lab's live run page (needs agent-lab's run app running with this code landed; the path picking is covered by the test).
