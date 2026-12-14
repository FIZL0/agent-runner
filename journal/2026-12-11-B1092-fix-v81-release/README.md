# B1092: fix the V81 release

Reproduced: on main `agent_runner/__init__.py` was still 0.117.0, and `gh release list` showed v0.117.0 as latest. The release workflow did not fail: every run passed with "v0.117.0 already released". V81 was ticked (commit 0aa99631, "plan: tick V81") with no version bump or changelog move, so there was nothing new to release.

Fix: bumped to 0.118.0 (minor: features and fixes, nothing breaking per docs/SETUP.md#versions) and moved the Unreleased entries under `## 0.118.0 (2026-12-11)`. After the merge, the workflow tags and publishes v0.118.0.

**Not verified**: that the release appears. That happens only after the merge to main, and the runner checks it.
