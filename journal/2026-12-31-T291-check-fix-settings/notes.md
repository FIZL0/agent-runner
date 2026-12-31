# T291 Run F886's skipped live check

- Looked for a live task since F886 whose fix was a runner.local.toml change: none (agent-lab T53 was closed by the person editing the file by hand, before F886).
- Found: this very session's brief (written by the running runner) has no "Fix runner settings yourself" paragraph and still says "Never touch the main checkout" with no exception, though main's brief.py has both (F886). The runner process in use was started before F886 landed, so live sessions do not get F886's text until the runner restarts.
- tests/test_brief_fix_settings.py passes on main's code: the brief rendered from it carries the paragraph and the path.

**Not verified**: the live check itself (a task with a runner.local.toml fix landing with no Needs you item): no such task exists, and live briefs lack F886's text until the runner is restarted on current code.
