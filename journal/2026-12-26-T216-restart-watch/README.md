# T216: watch the run page across a real forced stop and restart under merge load

Ran tests/test_web_run_state.py: passes (kept snapshot leaves out up/run; events stream glances "up" within 3 s while a slow first snapshot is simulated).

Did not force-stop the live run myself: stopping the real run from inside a slot would end other agents' sessions and merges in flight, and the idle demo run has no merge load to reproduce the slow first snapshot.

**Not verified**: the live look of the run page across a real forced stop and restart beside many merges; needs the person to restart the run during a busy merge time and watch the page (refresh too): it should show the run as up within seconds, never "Not up" or "Lost the connection" for long.
