# B1375 control press test: KeyError 'before'
- Ran tests/test_web_control_press.py on main code in this worktree: passes here (all checks passed), so the reported KeyError is timing: the page driver threw (card() not drawn yet under load) before its first look, leaving no steps.
- Fix: the driver waits (up to 10 s, re-rendering) for the Run card before its first look; the test reports a clear FAIL with the driver's output instead of a KeyError when no 'before' step exists.
- After: suite passes.
**Not verified**: could not reproduce the failure itself (passes on main here); the load condition was not recreated.
