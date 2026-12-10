# B1069: every action on an outcome card works

Reproduced on main (before.txt): tests/test_outcome_actions.py presses each action an outcome-* card offers.
- Opening the card loads its task's text: `task_text('outcome-B1021')` refused "a task id (F83), not 'outcome-B1021'"
  (the fold's error, with its Retry button: the reported message).
- Later (`plan shelve {id}`) and Drop (`plan drop {id}`) refused "a task id (F82)" in `control_argv`.

Fix (after.txt: all pass):
- `ui_model_need.task_text`: an outcome item's text is its task's (`plan B1021`); the by-hand list has none (ok, empty).
- `ui_model_controls.control_argv`: a Needs you `plan shelve` takes an outcome id (plan shelve settles it itself).
- Drop is no longer offered on an outcome card: `plan drop` is for plan tasks; the card has its own close/drop answers.

The fix lives in ui_model_need.py and ui_model_controls.py, not the files the task named (outcome.py,
ui_model_queue.py): that is where the refusals are.

**Not verified**
- A click on the live run page: the test calls the same server functions the page's buttons call.
