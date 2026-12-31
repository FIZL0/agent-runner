# T300: what leaks unnamed tmp* folders into /tmp

/tmp held 7621 `tmp*` folders, new ones still appearing (STATE, cfg/p/q, opentennis...).

Found: 72 suites never import `tests/_check.py`, so its TMP_ROOT does not cover them; 37 of those
make temp folders. Added `tools/tmp_leaks.py`, which runs suites each with TMPDIR pointed at a fresh
folder and lists what is left after the suite ends (then removes it).

Results:
- of the 37 non-_check suites, 9 leaked unnamed tmp* folders: chat_settled, control_prune, home_boot,
  lab_proxy (named lab-*), merge_retry, settled_elsewhere, slot_headers, spare_all, state_file.
  Fixed with `tests/_tmproot.py` (one temp root per suite, removed at exit), imported by those 9.
  Rerun: 0 of 9 leak, all 9 pass.
- of the 426 suites importing _check, only test_check_exit left one folder, and it is named
  (`agent-runner-test-*`), not an unnamed tmp*. Filed as a low follow-up.

Did not touch `tests/_check.py`: the leaks were all in suites that never import it.

Did not delete the 7621 existing /tmp/tmp* folders: other sessions' running suites may own some of
them, and B1346 already cleaned the old ones once.

**Not verified**: the whole gate was not run by hand here; `done` runs it.
