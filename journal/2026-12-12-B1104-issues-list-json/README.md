# B1104: issues_watch filed nothing: gh issue list has no authorAssociation

Reproduced: `gh issue list --json number,authorAssociation` in this repo exits 1 with
`Unknown JSON field: "authorAssociation"`, so open_issues returned None silently on every look.
Test: tests/test_issues.py has a canned gh that rejects unknown --json fields as gh does (before.txt: the
check fails on main's code; after.txt: passes, plus a live read-only run against this repo listing #11-15
with their OWNER roles).

Fix: open_issues asks only fields gh has and says why through `say` (watch_issues passes `log`) when the call
fails; `add_roles` reads author_association from `gh api repos/{owner}/{repo}/issues`, called only when
issues_trust is "contributors" or "members" and there is a new issue.
Also documented F756's issues_reply in docs/REFERENCE.md (test_runner checks every [run] key is there; F756
had missed it).

**Not verified**: #11-15 actually filed by a running run after the merge (needs the merged run's next look).
