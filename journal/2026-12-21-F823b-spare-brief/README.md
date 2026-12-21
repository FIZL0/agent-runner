# F823b: what a (spare) task does

- New `agent_runner/spare_prompt.py`: the (spare) brief (old Needs you items over 7 days first, else one new researched
  idea checked against plan, DONE.md and dropped tasks; one findings page in docs/spare/ ending in one DECIDE whose
  options are the build tasks; normal model/effort, never max; no publishing outside the repo) and `refusal`.
- `done.py`: `spare_refusal` refuses a (spare) task whose diff (vs its base, plus untracked files) changes anything but
  docs/spare/, journal/, the plan dir and CHANGELOG.md.
- `brief.py` (not in the task's file list, but the brief has to be wired somewhere, as audit is): one `elif` before
  research_task, so a (spare) task gets this brief instead of the plain research one.
- Model: no override is set, so the kind's normal model and effort apply.
- Dry run: `dry-run.txt` here, the task line and brief it would queue on this repo.

**Not verified**: a real (spare) session end to end (needs the weekly reset window and an idle run); `spare_refusal`
inside a real `done` is covered only through `spare_prompt.refusal` unit tests.
