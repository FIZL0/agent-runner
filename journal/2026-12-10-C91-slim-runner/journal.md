# C91 slim runner.py

Surveyed only; no code change. 82 test files use R.X (3199 uses), 31 distinct names patched via R.X = v, plus mock.patch.object(R,..), setattr(R,..) and a shared TR.R across suites. A safe migration needs a per-name owner map and a tool to rewrite each form; too large for one unattended pass without risking the gate.

**Not verified**: none (nothing changed).
