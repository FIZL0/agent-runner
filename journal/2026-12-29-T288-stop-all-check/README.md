# T288 stop --all against two runs

Added an end-to-end case to tests/test_stop_where.py: two temporary git projects, real `stop_all` with the real `stop_one` subprocess; both get .runner/STOP and a line each; `--undo` removes both.

Did not stop the live runs on this machine: they include the runner running this very task.

**Not verified**: two real looping runs exiting after the STOP file (the loop honouring STOP is covered elsewhere; stopping live runs here would stop the person's runner).
