# B1190a done --blocked --recheck

Added `--recheck CHECK[,CHECK]` to `done`: refused without --blocked, with a DECIDE, or with a check until.read
refuses (recheck.refusal, in done_refusals.recheck_refusal); otherwise stored with recheck.keep after the --step
flags are written. Test: tests/test_done_recheck.py.

Reproduced: obvious — the flag did not exist on main (argparse rejects `--recheck`), so the "writes recheck into
the ask file" check fails on main; nothing a person saw to recreate.

**Not verified**: none (full gate runs in done).
