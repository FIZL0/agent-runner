# T80 reproduce test_hung load failure

Ran tests/test_stop_now.py 3 times with 32 busy-loop CPU hogs (one per core, nproc=32) after T72/T56 fixes: all checks passed each time, test_hung included. Original failure not reproduced; T72 fix holds under this load. No code change.

**Not verified**: load from the full parallel gate with several slots (memory/IO pressure) not recreated exactly; CPU hogs only.
