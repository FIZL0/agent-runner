# B1318: prune_notes crashed with no repository loaded

Why obvious: control_misc.prune_notes (C113) called `state.C.notes('')` with no check that `state.C` is set; page snapshots in tests run with `state.C = None`.

Before (main code): `python3 tests/test_lazy.py` failed in test_side_no_sideways_scroll with
`AttributeError: 'NoneType' object has no attribute 'notes'` (control_misc.py line 300).

Fix: prune_notes returns 0 when `state.C is None`. Added test_prune_notes_without_repo to tests/test_lazy.py.

After: `python3 tests/test_lazy.py`: all checks passed.

**Not verified**: none.
