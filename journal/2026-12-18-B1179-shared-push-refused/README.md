# B1179 shared branch stays unpushed once origin "moves"

Could not reach iFizBox (ssh omarchy-desktop: name does not resolve from here), so reasoned from code.
merge.upstream() returns '' only when origin/main is already in the merge (or the fetch failed). With
origin/main an ancestor of main, the push fails only because the remote *refuses* it (hook, protected
branch, a GitHub token without `workflow` scope when a release touched .github/workflows). gitops.push
then always said "origin/main has moved ... the next merge takes it in", which can never happen: the
real cause was hidden, so main stayed unpushed for good.

Why B967's check missed it: it tested a ticked task's branch ahead of main getting merged, never a
shared-branch push the remote refuses; test_shared_push only covers a remote that truly moved.

Before (main's code): tests/test_shared_push_refused.py (bare origin with a refusing pre-receive hook)
FAILED: "it does not say the remote has moved: ! main did not push: origin/main has moved (or refused it)..."
and "with the remote's own words".
After the fix: all checks passed; tests/test_runner.py passes (incl. test_shared_push, a real move).

Fix: shared push checks whether origin/main is in main; if so it says the remote refused it, with the
remote's own lines. upstream() logs a failed fetch instead of returning '' silently.

**Not verified**: the actual iFizBox log/refusal cause on the ryha desktop (host unreachable from here).
