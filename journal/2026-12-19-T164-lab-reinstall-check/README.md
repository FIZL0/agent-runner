# T164: real agent-lab reinstall check (for F817)

Ran `web_lab.upgrade()` on this machine with no stamp file:
- `lab_rev()` gave the checkout commit be084ec; `upgrade()` returned True.
- `uv tool install --force --reinstall ~/repos/agent-lab` ran: the installed package files are fresh (timestamp of the call).
- The stamp `~/.cache/agent-runner/agent-lab.rev` now holds be084ec; a second `upgrade()` returned False (no reinstall).
- `agent-lab` still runs (prints its usage).
- `uv tool list` still says v0.1.0: that is agent-lab's own pyproject version (it tags no releases), not a stuck install.

No code change.

**Not verified**: none.
