# F759 Tools page: unused devices fold to one row

- toolCard: a device this project does not use draws one row (name button, "not used here", Used here switch); pressing the name opens the whole card (S.toolOpen), pressing again folds it.
- Used devices first, then unused; Machines card moved to the top of the Devices section with a line saying it lists this machine and the SSH devices.
- devices.py unchanged: the snapshot already says `used`.
- Test: node render in tests/test_web_tools.py (folded row, used card, opened card).

**Not verified**: no screenshot of the live Tools page (needs a run page with an unused device; the node render test covers the markup).
