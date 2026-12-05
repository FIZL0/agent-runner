# V63 release 0.104.3

Patch bump (Unreleased held only fixes B999a-c): version 0.104.2 -> 0.104.3, CHANGELOG heading moved.

**Not verified**: release workflow and `gh release view` run after the merge; the runner checks them.

Gate failed in tests/test_shot.py: chromium's child processes wrote to the temp profile after kill, so TemporaryDirectory cleanup raised ENOTEMPTY. Fixed with ignore_cleanup_errors=True in agent_runner/shot.py capture().
