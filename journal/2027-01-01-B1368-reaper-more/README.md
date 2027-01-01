# B1368 — the other places that start a command or agent, under the reaper

Before (main's code): tests/test_reaper_more.py, each place runs a command that leaves a `setsid sleep 300`:
all 12 checks FAILED on main — gitops.shell (done's gate, state.hook: before_start/join/retest/slot_clean), its
time-out, done.gate, state.hook, on_exit (ended and stopped past its time), until check:NAME (ended, past its time),
a tool's check (ended, past its time), the review one-shot (ended, past its time). The detached sleep outlived each.

Fix: reaper.shell_args (gate_argv as Popen args) and reaper.end_group (SIGTERM the group so the reaper ends what
it started, then SIGKILL). gitops.shell runs under the reaper with reaper.stopping; exit_hook.start/stop,
until._named, shared_tools.run_check use shell_args + end_group; review.claude_once runs session_argv in its own
session and end_group on time-out. The reaper's "ended N left running" note moved to stderr so an agent's answer
on stdout stays clean (test_reaper updated to read both).

After: test_reaper_more all pass; test_reaper, halts_on_exit (first failed: end_group used wait(timeout=), which
exit_hook.Left lacks; made positional), hooks, until, shared_tools, review, gitops, done, state pass.

"Watchers" in the brief: read as the tool check commands (shared_tools.run_check) the watcher runs.

**Not verified**: B1351's skipped check (stop now of a fix session on a live run ends its detached children):
needs a live run with a fix session; not run here.
