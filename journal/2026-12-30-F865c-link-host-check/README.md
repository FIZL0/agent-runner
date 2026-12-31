# F865c: launcher says when the other-devices link's host does not resolve

- New agent_runner/link_check.py: a Lookup on a daemon thread (socket.getaddrinfo, 2 s limit); `note(row)` only reads its state on each redraw, never waits.
- cmds.py: launch() arms the lookup (row['link_check'] = ON) once per launch, only when drawn to a terminal (so tests with a stub `show` never do DNS); both launcher texts add the dim line. cmds.py kept at 1500 lines.
- Decision: a lookup that passes the time limit also gets a line ("did not resolve within 2 s"); one that resolves says nothing.
- tests/test_link_check.py: stubbed fails / resolves / hangs; test_cmds passes.

**Not verified**: the look in a real terminal against a real unresolvable host (needs a broken tailnet name; the text paths are covered by the tests).
