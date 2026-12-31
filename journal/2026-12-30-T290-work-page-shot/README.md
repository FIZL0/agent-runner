# T290: the Work page shot F887 skipped

B1325 has landed, so the live run page runs main with F887 in it.
- `run shot <live run page> --width 390 --click '.tab[data-view="plan"]'`: Work page, no sideways overflow.
- Same, plus `--click '[data-workjump="parked"]'`: On hold · 12, every task shown as a card (Bring back / Drop / Chat); no overflow.
- `python3 tests/test_web_work.py`: all checks passed.

Seen: a small white patch sits at the left end of the sticky chip bar ("Running 4/5") after the jump; cosmetic, not from F887's change.

**Not verified**: whether the order is newest first could not be told from the picture (the cards show no times); the suite's test covers the order.
