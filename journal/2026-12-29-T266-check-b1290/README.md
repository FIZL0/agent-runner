# T266: check B1290 (stop on paused runs)

Ran tests/test_pause_hold.py: the B1290 case (a stop on a paused run ends it, not Stopping for ever) passes.

**Not verified**: pressing Stop all on the real paused runs. On this machine it would stop every live run, including the other agents sessions working now, so a person must do it at a quiet time.
