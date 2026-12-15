# B1161c: tell the person when a run died

Before (main's code): tests/test_home_runs.py died_run_is_restarted with a `push` hook failed on main:
`TypeError: RunWatch.__init__() got an unexpected keyword argument 'push'` — Home's run watch sent no push at all.

Fix: RunWatch pushes one line per died run ("<project>: the run died without a stop (<cause>); Runner Home started
it again" / "could not start it again") to the run's own and Home's web-push subscriptions (push_run_died). The
run page line is the existing run.log line (B1161b), which the page's log tail (last 20 lines) shows; the test
now checks it is in that tail.

After: the suite passes: one push naming the project and oom-kill; none for a run a person stopped.

**Not verified**: a push arriving on a real phone (needs a subscribed device); the run.log line can scroll out of the
page's 20-line log tail once the restarted run writes more lines.
