# B998: no auto release while Unreleased is empty

- Reproduced on main's code with tests/test_auto_release_unreleased.py (parse test stubbed out): "idle: none" failed, an idle release was queued with an empty Unreleased section.
- Fix: `autorelease.nothing_to_release(branch)` reads `CHANGELOG.md` from the branch (git show); when it has an `## Unreleased` heading with no entry under it, `auto_release` queues nothing (idle and by count). No CHANGELOG, or no Unreleased heading: unchanged behaviour.
- After: the new suite and test_auto_release_starved pass.

Next: none.

**Not verified**: a live run going idle on the real repo (needs the loop running for real); covered by the temp-repo suite.
