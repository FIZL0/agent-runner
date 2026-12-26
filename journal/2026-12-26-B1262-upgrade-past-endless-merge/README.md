# B1262: auto_upgrade goes ahead past restart_wait of merging

Obvious code fix: `upgrade_tick` passed `bool(run.merging)` to `auto_upgrade`, so a merge thread that never ends held the upgrade for ever.
Now `merges_hold_upgrade` notes when merges began (`run.merging_since`) and stops holding once they have run past `[run] restart_wait`, as `restart_holders` does for the restart.

Before (main's code, new test): `FAIL auto_upgrade goes ahead once merges ran past restart_wait`, `FAIL no merge: the clock is reset`.
After: tests/test_loop_upgrade.py all ok.

**Not verified**: a live sunbird run with a held queue entry (no such stuck run here); the unit test covers the decision.
