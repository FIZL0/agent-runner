# F853 repeat flakes queue a T task
Added flake_marker.repeat_flakes/queue_fixes/plan_hooks; merge_run._flake calls queue_fixes after recording a flake (run queue only).
Dedup: flake_tasks.json beside flakes.jsonl keeps file -> task id; no new task while that id is open; plan add's own duplicate refusal also applies.
merge_health.py not changed: the hook belongs where flakes are recorded.
**Not verified**: a live run filing the task through real `run plan add` (id parsed from its stdout by regex); flakes.jsonl has no output field yet, so the task points to the gates' logs unless one is recorded.
