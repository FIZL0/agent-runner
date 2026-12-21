# V95 Release after the app user

Checked the precondition before releasing: F824 landed only part 1 (agent_runner/app_user.py, its test passes),
but F824 was split and parts F824a-e (queueing, brief wiring, cost cap, privacy, docs) are still open.
`agent-runner settings` does not list app_user (F824 reads the toml directly, not via config.py), and no
REFERENCE section tells a project how to turn it on. So the app user is not "really in": no release made.
Blocked with --after F824a..F824e so it reopens once they land.

**Not verified**: release workflow / gh release view: no release was made.
