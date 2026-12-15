# T146 CHANGELOG.md merge conflicts

Found already fixed on main by B1148 (fae091836): `.gitattributes` has `CHANGELOG.md merge=union`,
and `git check-attr merge CHANGELOG.md` reports `union`. Nothing left to change in merge.py.

**Not verified**: none (attribute checked with git check-attr; union is a git built-in driver).
