# B1357: fix V147's missing release

Before (on main): `gh run list` shows every release run green; `gh release list` latest is v0.160.0, while main's
CHANGELOG Unreleased holds 11 entries and `__version__` is still "0.160.0". The workflow did not fail: V147 itself
wrongly concluded "nothing new since 0.160.0" and never bumped, so the workflow had nothing to release.
Obvious: the version line was never bumped (no failure log exists).

Fix: bump to 0.160.1 (no breaking changes per docs/SETUP.md#versions), move Unreleased under `## 0.160.1`.
The workflow tags v0.160.1 once this merges.

**Not verified**: the release itself (runs after the merge; the runner checks it).
