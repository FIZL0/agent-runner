# B1309 finish waits for a running done

Why F859's check missed it: F859 was about memory-pressure start holds; its check (fake pressure files, lone run,
jobs setting, shared cores) never ran `finish` beside a running `done`, so nothing covered this race.

Fix: `done` in a slot leaves `slot<N>.doing` with its pid (removed at exit); `finish` waits up to 540 s
(AGENT_RUNNER_FINISH_WAIT) for that pid to end, then refuses with the reason if it still runs.

Reproduced: tests/test_done.py `test_finish_waits_for_done_b1309` run against main's code (git archive main into
/tmp/b1309main): printed "finished: this session ends..." and `FAIL finish refused while done runs`, `FAIL no end
mark left`. On this branch: all checks passed.

**Not verified**: a real slot session with `done` in the background (no live slot to race here); the unit test fakes
the done with a sleeping process.
