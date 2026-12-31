# B1352: an idle run burns CPU

## What I measured (before)
- Live run on this machine (main checkout, pid from .runner/run.pid, 5 slots busy): utime+stime grew 2454 ticks in 60 s = **41% of a core**; again 1111 ticks / 30 s = 37%.
- Per thread: the main loop thread used only ~6% of a core; the rest went to the run page server's short-lived request threads, i.e. the events stream building the snapshot.
- py-spy cannot attach (ptrace_scope=1, not its parent), so I profiled `run_snapshot()` with cProfile in a separate process on the same project (/tmp/b1352/prof.py).
- Snapshots.get rebuilds every TICK (2 s) while any page is open; one build took ~0.95 s warm → about half a core.

## Top costs (cProfile, 5 builds)
1. `ui_model_queue.split_parts` → `after_name` → `plan_concepts.short_title`: 5525 short_title calls per build (every DONE.md line named again for each split task): ~0.5 s of the ~1.5 s profiled build.
2. `merge_rows.link_of` → `watch.last_session` glob over slot logs each build for a merging task with no link yet (misses were not cached).
3. `outcome_triage.covered_by`: 3 regexes over every plan line for every hand ask.
4. Then: status.waiting_ok / outcome asks, session_rows, read_events, config.notes (mkdir + main_checkout each call).

## Fix
- `short_title` and `after_name` are pure: `functools.lru_cache`.
- `link_of` remembers a miss for LOOK_AGAIN (60 s); forgotten once the task stops merging.
- `covered_by` skips lines that do not hold the id (same result: every pattern needs the id).
- `Snapshots`: when a build comes out the same (ignoring its `at` stamp), the next is built after twice the wait, up to REST = 10 s; a STATE change, an action (fresh()) or any change goes back to every TICK. A page at rest is therefore up to 10 s late only for what changes outside STATE and actions.
- Build: 0.95 s → 0.25 s warm.

## Checks
- **Before, on main** (main checkout code, /tmp/b1352/rest.py: Snapshots.get every TICK for 600 s, as an open page's events stream): `204 snapshots in 602s, cpu 177.9s = 29.6% of a core, 872 ms each`.
- After caches only: `14.9% of a core`.
- After all (branch code): `273 snapshots in 600s, cpu 43.6s = 7.3% of a core`. The run was not at rest (5 slots busy): over 120 s, 29 builds, ~10 of them with changed content (merge_queue, sessions, queue…), so the backoff seldom held. At rest each build is ~0.25 s per 10 s ≈ 2.5%.
- tests/test_idle_cpu.py (new) fails on main (`AttributeError: 'function' object has no attribute 'cache_clear'`, run from a `git archive main` copy in /tmp/b1352/main) and passes on the branch. test_web_stream_slow, test_web_status_view, test_outcome_triage, test_web_home, test_plan_concepts, test_ui_model pass.

## Why B1319's (and C113's) check missed it
B1319 fixed `last_session` reading whole logs (rchar), and its check measured bytes read, not CPU. The CPU was not in reading: it was the snapshot rebuilt every 2 s, mostly regex work on plan titles (short_title) that no byte count shows.

## Not verified
- The 10-minute measurement on a run truly at rest (no slot busy): this machine's run had 5 busy slots the whole time and I may not stop it; the at-rest figure (~2.5%) is worked out from build cost and REST, plus the unit test of the backoff.
- omarchy-desktop's iFizBox run: not reachable as a device here.
