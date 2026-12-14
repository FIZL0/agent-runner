# B1148 Merges stall on CHANGELOG.md conflicts

About 20 tasks failed their merge with "Automatic merge failed" in CHANGELOG.md. Every task adds a line at the top of `## Unreleased`, so any two tasks merged one after the other conflict there, and the repair session committed nothing.

Fix: `.gitattributes` sets `CHANGELOG.md merge=union`, so git keeps both sides' lines. This is git's own merge driver, so it covers every merge path (queue stack, land, repair) with no runner code changed.

Check: tests/test_changelog_union.py, two branches that each add an Unreleased line, merged one after the other.
- On main's .gitattributes (before the fix): `FAIL two branches that each add a CHANGELOG line both merge`, `FAIL with no conflict markers left`.
- After the fix: all ok.

**Not verified**: parked tasks retried through the live queue. They retry after this lands.
