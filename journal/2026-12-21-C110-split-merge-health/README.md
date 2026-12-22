# C110 split merge_health.py
Split into merge_health.py (parse/stats/findings/page), _runs (find logs), _looks (queue/drop looks, old ask), _tick (due, run_check, tick, main). Tests split likewise (test_merge_health_looks.py). loop.py and test_sched use merge_health_tick. Posix-scan baseline moved to _runs. R60-R62 files narrowed to plan/merge-health.md (R59 no longer exists); generated looks name that file too.
Mistake: ran `python3 -m agent_runner.merge_health_tick --help` which ran a real check once (stamp only).
**Not verified**: full gate (run by done).
