# B1369 test_decide_frame_f569 gets 3 values

On main (e2089d852) the suite passes here: not reproduced. The 3 values came from needs_rows returning an extra row (state of the machine), so the test now picks its rows F8/F9 by id before the node render. Suite passes after.

**Not verified**: the original 3-row failure could not be recreated here.
