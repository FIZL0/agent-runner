# B1317 Home calls a merging run idle

- Test added in tests/test_home.py: run up, running {}, merging ['B9'] -> state 'running', row_group 0.
- Before the fix (main's code): `FAIL B1317: a run merging with no task running is busy, not idle`.
- Fix: home.py project_row state counts STATE's `merging` as running. After: test_home passes, 0 FAIL.
- Obvious fix: the state line read only `running`, never `merging`.
- Checked the others: ui_model_snapshot.run_say/idle_for already count merging (B1224); tray counts any session row whose state is not 'idle', and merging rows have state 'merging', so it agrees. No change there.

**Not verified**: none.
