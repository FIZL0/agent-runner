# F792 host:NAME until check
Added `host:NAME` to until.py: `ssh -o BatchMode=yes -o ConnectTimeout=5 NAME true`; exit 255 (ssh's own failure) is not yet, any other exit passed (the host answered). Name pattern refuses anything starting with `-` (no ssh options). Tests fake ssh via `U.SSH`.
Decision: kept to the task's files; the help texts in done.py/brief.py/plan.py listing check kinds were not changed (other tasks' files).
**Not verified**: a real ssh to a sleeping host (tests fake ssh); the brief's lists of check kinds do not mention host: yet.
