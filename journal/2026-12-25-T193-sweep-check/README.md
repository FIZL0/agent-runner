# T193: check the Needs-you review on Runner Home

Installed agent-runner is now 0.142.0 and Runner Home (agent-runner-home.service) runs the sweep every 10 minutes.
`.runner/need-review.jsonl` had not changed since Dec 22, and the Home journal shows why: every close and
reword fails with `can't open file '.../site-packages/run'`. `need_review_sweep.plan_cmd` called the clone's
`run` script, which an installed package does not have. So the Filtered-by-the-review fold could never fill from Home.

Fix: `plan_cmd` uses `config.runner_cmd()` (the clone's `run` if there, else `python -m agent_runner`).
Need-review suites pass.

**Not verified**: the Needs you count before/after a sweep on Home with the fix; it needs a release carrying
this fix installed and Home restarted, which restarts every session, so I did not do it mid-run. Follow-up check filed.
