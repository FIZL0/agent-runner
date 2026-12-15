# B1158 CHANGELOG.md merge conflicts

Already fixed on main by B1148 (fae091836): `.gitattributes` has `CHANGELOG.md merge=union`,
and tests/test_changelog_union.py merges two branches that each add a line, with no conflict (passes).
The merge-health count of 98 repairs predates B1148. No code change here.

**Not verified**: none.
