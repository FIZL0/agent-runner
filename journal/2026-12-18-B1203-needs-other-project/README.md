# B1203: a project's Needs you shows only that project

Looked at iFizBox's real Needs you over ssh (`ssh omarchy-desktop`, `agent-runner needs` in ~/repos/iFizBox).

- **R144** is a task in iFizBox's own plan: the old merge-health question ("Merge health found 1 thing(s) off in
  lumen …: which recommended change should be queued?"), filed before C108 changed merge health to stop asking
  and file looks in the agent-runner plan only. C108c's `drop_old_item` drops that old question, but only from
  `run_check`, and the check's stamp (`merge_health.json` in the user config folder) is shared by every run on
  the machine: whichever run ticks first does the check, so iFizBox's run never got to drop its own R144.
- Fix: `merge_health_tick.tick` drops this project's old question once per run process, before the due check
  (in a thread, like the check).
- **c73 / c81** are control-session questions asked in iFizBox's own chat, and both name iFizBox (its
  simulator checks at the usage %, its outcome cards' re-sort). They are iFizBox's items, not another project's, so I
  left them alone. If the person meant those should never be asked in a project chat, that is separate work.

## Check
Before (main code): `python3 tests/test_merge_health_looks.py` →
`FAIL old ask: a run whose check is not due still drops its own old ask`.
After: all checks passed.

## Not verified
- Did not watch R144 disappear from iFizBox on omarchy-desktop: that needs this release installed there (it
  upgrades by itself) and its run restarted. Ran nothing on the person's run.
