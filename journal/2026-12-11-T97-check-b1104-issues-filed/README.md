# T97: check that GitHub issues #11-15 get filed after B1104

The run restarted on B1104's code at 18:20. I checked the same calls the run makes, from the main checkout:
- `ci.reachable(gh)` returns '' (gh can see the repository)
- `issues.open_issues(gh, labels_of(True))` returns [11, 12, 13, 15, 16] (gh issue list now exits 0)
- `gh api repos/{owner}/{repo}/issues` gives author_association OWNER for all five

So the B1104 fix works: the list no longer fails.

The run still filed nothing between 18:20 and 19:17 (`.runner/issues.seen` stays at 5-10; nothing in run.log).
`watch_issues` runs only when MERGE is free, and no merge landed in that hour: `run status` shows 14
tasks "merging" and merge-gate.log was last written at 18:38. So the watcher has had no chance to run. The
merges look stalled; that is outside this task.

No code changed.

**Not verified**: issues #11-16 actually filed as tasks by the live run. MERGE was never free in the hour I
watched (19:17 last look); look at `.runner/issues.seen` once merges land again.
