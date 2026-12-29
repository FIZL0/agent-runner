# F872 [run] followups = "auto" | "ask"

Did: config default `followups = "auto"`; setting words (Inbox group, choices Start them / Hold for me);
sched.followups_held + Held.low_held + holds() reason 'followup' + explain wording. With "ask", open
`(follow-up, low)` tasks never start and are not parked, so they never reach Needs you. Start = `plan edit ID --pri normal`, Drop = `plan drop ID`.
Test: tests/test_sched.py test_followups (both values); test_settings passes (had to drop a task id from the
DEFAULTS comment and shorten the description).

Not done here: the Plan page's collapsed list with Start all/Start/Drop — page files were not on this task's
file list; filed as F875 (after F872).

**Not verified**: the Plan page list (not built, F875).
