# B1159 a tapped DECIDE answer whose task plan add refuses

Why B1019's check missed it: B1019 tested that an answer (typed words or 'About your question') settles the card;
every stored task in its fixtures had a valid kind, and queue() never looked at add()'s result, so a refused
task could not show up in any of those checks.

Reproduced (before, on main's option_tasks.py): the new test `refused_kind_b1159` in tests/test_option_tasks.py
fails on main (AttributeError: no `flagged`; and main's queue() hands ['fix', ...] to add and returns it as queued,
leaving the claim so the question reads as settled). After the fix all checks pass.

Fix (option_tasks.py only): `task_problem` checks a task's kind with plan.check_kind; `flagged` lists options with
such a task and `counts` leaves them out (no button offered as queueing); `queue` skips/collects refused tasks
(kind problem, or add() returning ''), keeps reasons in REFUSED, returns only queued tasks, and drops its claim when
nothing was queued; `answered_note` says "NOT queued: <reason>" when REFUSED is not empty.

**Not verified**: the run page item for a partly refused tap (ui_model_chat/ui_model_need not in this task's files):
when all are refused, both paths already treat an empty queue() as nothing queued (chat shows "Nothing to queue",
Needs you sends the answer to the session). A refusal from plan add for a reason other than kind in the chat path
(its add lambda returns None) is not caught in REFUSED; the kind check covers the reported case.
