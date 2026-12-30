# F887 On hold shows every task, newest first
- workList gets an `every` flag: all rows, no Show all; past WORK_MORE (15) rows the search field shows.
- On hold passes every=true and reverses parked+shelved rows so the last added is on top. Done unchanged.
- Test test_on_hold_every_row_f887 (node): 13 rows, F12 before F0, no Show all, Done 5 + Show all. Passes.

**Not verified**
- Screenshot at 390: the page-test harness (U.page/snapshot) crashes on main in ui_model_controls.prune_notes (state.C None), filed B1325; the live run page serves main's code, not this branch.
- tests/test_web_work.py as a whole exits 1 for that same pre-existing crash (test_phone_chips_b1091).
