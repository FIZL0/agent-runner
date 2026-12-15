# F802 `plan ask`: a DECIDE's option tasks, checked at ask time

Added `plan ask "QUESTION" --option NAME <plan add args> [--option …] [--project DIR] [--item ID] [--name N]`
(`option_tasks.ask_command`, dispatched from `plan.main` before the plan lock, as it edits no plan). Each task is
checked by `option_tasks.add_problem` the way `plan add` checks it: kind (`check_kind`, listing the kinds), flags
(`add_args`), `--needs`, files/test required, `--after` ids known in TODO/DONE, word-for-word twin, and the
"already open, may be the same work" check (unless `--force`). Any refusal stores nothing, exit 3. Valid: written
via `option_tasks.store`, kind words stored as their letter.

Control brief (guide_control.py) now says to use `plan ask`, with the kinds inline. It had to stay under BRIEF_MAX
with a Windows-long `[run] command`: first wording failed test_control's inline-wording check; `{cmd}` dropped
there (the line is above the "bare command" note) and text shortened; now 9496 of 9500 chars, tight.

Decision: `--project DIR` checks against DIR's plan and stores in DIR's notes folder, as the task text says
("another project's folder"), though guide_topics (B1093) says questions go in this run's folder.

Tried and failed: a near-duplicate test with one other task was not caught by `similar` (rarity weighting needs
more tasks); the test seeds three as test_plan does.

**Not verified**: a real tap from the run page on a `plan ask`-stored question (tested via `option_tasks.queue`
calling the real `plan add` in a temp repo instead).
