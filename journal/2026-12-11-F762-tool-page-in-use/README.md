# F762 Tools page: show a tool page that is in use

- New `agent_runner/page_port.py`: port of a local page (`:PORT`, http://localhost:PORT), a connect probe, and the
  listener's process name from `ss -Hltnp` (best effort; '' when not told).
- `devices.page_state`: when the runner's own command is not running but the port answers, state `in use`.
- `devices.page_start`: refuses to start when the port answers: "<tool> did not start: port N is already in use by X".
- Page (130-tools.js): `in use` reads "in use, started outside the runner", shows Use and no Start/Stop; Needs you links Use.
- Test in tests/test_tool_page.py holds a port with a plain listener. First try used listen(1) and the unaccepted probes
  filled the backlog, so later probes timed out: the test now listens with a backlog of 64.

**Not verified**
- No screenshot of the card in the `in use` state: the JS change only swaps the words and buttons; tests cover the state.
- The process name from `ss` on a real iFizBox simulator: depends on `ss` and same-user processes.
