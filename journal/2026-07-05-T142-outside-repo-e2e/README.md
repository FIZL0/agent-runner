# T142: run `done --outside-repo` end to end

Ran the real `run done T142 ... --outside-repo "~/.config/hypr/x"` in this worktree:
- docs/SETUP.md unchanged: refused, rc=2, "docs/SETUP.md is unchanged ... Nothing ticked." No commit made.
- SETUP.md given a line with a home path and the username: refused, rc=2, "gains personal details (a home path, your username)". No commit made.
- SETUP.md given a clean line (`~/.config/hypr/<file>`): `outside_repo.refusal` returns None (pass path), checked by calling it directly so `done` would not commit the probe line.
- Probe line removed; no product change.

**Not verified**: the pass path through the full `done` command (it would commit a probe line to SETUP.md); the function it calls was checked instead.
