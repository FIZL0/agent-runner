# T169: live run with real agent fix and repair sessions

Carried in the B1185 session. The check is a live run of the merge queue where a finished task's gate
fails or conflicts and real agent fix/repair sessions run, then the task lands.

Not done here: this session is itself a slot in the live run; starting a second live run with
real model sessions on purpose (a task made to fail) would spend the person's usage and push to
the shared branch. The fake-gate suites (tests/test_merge_queue_run.py) cover the paths.

**Not verified**: the live run itself (needs the person's go-ahead to spend sessions on a staged failure,
or watching the next real repair in History).
