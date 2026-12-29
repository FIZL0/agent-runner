# B1273 release:X.Y.Z until check

- Reproduced: added test_release in tests/test_until.py first; on main's code it failed 6 checks
  (release:1.5.2 refused as "no such check", no label, no run, no version: hint).
- Fix: until.py gets `release:X.Y.Z` (newest git tag vX.Y.Z / X.Y.Z of the project's main checkout >= X.Y.Z);
  `problem()` refuses `version:` above this agent-runner's version in a project that is not agent-runner,
  pointing to `release:`. The refusal sits in problem() (used by --until), not read(), so a block written
  earlier still runs. Help/brief/refusal texts name which to use.
- After: tests/test_until.py, test_brief, test_plan, test_done all pass.
- Existing iFizBox blocks on version:1.5.2 are not rewritten; they need re-blocking with release:1.5.2.

**Not verified**: none.
