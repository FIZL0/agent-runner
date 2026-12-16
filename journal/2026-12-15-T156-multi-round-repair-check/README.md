# T156: look at a real multi-round merge repair

Searched .runner/run.log, events.jsonl and the control/slot logs for repair sessions. Every real repair so far
ended after one round: F810 was repaired once, and F813's repair committed nothing. No real gate failure has
needed a second repair round yet, so there is nothing to look at.

To stop this chain of follow-ups, I filed no check to run later. The next time a repair needs two rounds, look at
run.log then.

**Not verified**: the multi-round repair path on a real failure, because none has happened.
