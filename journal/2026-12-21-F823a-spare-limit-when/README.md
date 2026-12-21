# F823a Spare limit, part 1: when to queue

Added `[run] spare_limit` (off) and agent_runner/spare.py: `verdict` (pure: every rule), `queue` (reads usage again
via watch_usage.account_usage, holds a per-login claims file + flock under ~/.local/state/agent-runner so two
projects on one login queue one task), `tick` (idle as audit.idle), `status_line` / run log hold-off reasons
(said once per new reason), EV_SPARE event. Hooked in loop_after next to audit.tick (one line, outside the
task's file list: without it nothing calls tick). setting_words got a minimal row (test_settings requires every
key to have words); F823c refines it.

Decisions: "open" (spare) = `[ ]` (queued or running); a `[~]` (spare) blocked on a person = unanswered proposal.
No live 5-hour window = 0% session use. Stale = reading older than 15 min. Reset passed = live_windows drops the
window or resets_at <= now: nothing queued.

Mistake on the way: my first edits ran in the main checkout (cd to the repo path); moved them to the worktree with
git diff/apply and restored those five files there (they had no other changes).

Session hitting the limit: no new code; cap_hold already suspends and resumes any task.

**Not verified**: a live run on a real login near a real weekly reset (needs the calendar); covered by fake-clock tests.

Review fixes: a 5-hour window with no % is unknown (holds off); a (spare) task blocked on anything but a person
counts as open; a dirty plan / wrong branch now says why in status; tests for tick with an idle and a busy run.
Not changed: a session that hits the limit needs no code (cap_hold suspends and resumes every task the same way).
