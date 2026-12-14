# B1070: 'stop the build' holds the task

What happened: a person asked a control session to stop a release build; it ran `stop --force`, the release task stayed queued and the next run started it again.

Done:
- Control guide's queue topic: "stop the build" / "stop that task" / "stop the release" maps to `plan cancel ID --yes` (held); `stop --force` only for "stop the run", and a cut task stays queued: say so. The /stop skill names `plan cancel` for one task.
- `stop --force` (stop_now.command) now says, per task a slot was on, that it stays queued and starts again on the next run, and how to hold it (`cut_line`).
- Test in tests/test_guide_control.py: guide routing, a `cancel.hold` task is skipped by `plan next` (what a new run picks), and `cut_line`.

Reproduced: before.txt is the new test on the main branch's guide (3 FAIL; it looked in the brief text, where the line also was not; on main the queue topic has no such line either). after.txt: all pass.

**Not verified**
- `stop --force` against a live run with a slot on a task (would stop a real run on this machine); `cut_line` and its use are covered by the unit check only.
