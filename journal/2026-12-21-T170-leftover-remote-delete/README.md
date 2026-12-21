# T170: check the remote delete of leftover/<ID> branches

Added test_drop_leftovers_remote_t170 to tests/test_done.py: a bare repo as origin holding leftover/B1, B1-2, B12, B2; drop_leftovers('B1') deletes B1 and B1-2 there and keeps the others. Passes; no code change needed.

**Not verified**: a real live landing against GitHub (the test uses a local bare origin, which takes the same remote delete path).
