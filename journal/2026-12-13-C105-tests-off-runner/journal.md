# C105
Converted tests off `runner as R`: reads use the owning module (m_<module> aliases, made by a one-off script); `R.x = v` became `N.x = v` and `mock.patch.object(R, x)` became `patched(x)` (tests/_names.py, via state.share so every module holding the name changes, as before). test_cost, test_merge_queue_run, test_no_claude by hand. test_runner and the 8 other touched suites pass.

**Not verified**: the full gate (the runner runs it in done).
