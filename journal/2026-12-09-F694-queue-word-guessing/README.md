# F694: carry on from control session 165 ("All three")

The person picked "All three": replace word guessing with commands for the agent's asks,
the person's replies and the "is this a UI task" guess. Queued them as three tasks with
separate files so they can run at once:

- F721: asks take steps/device from fields (need_detail.py, asks.py)
- F722: replies passed as values (control_held.py, merge.py)
- F723: `plan add --ui` flag instead of plan.ui_task word guessing (plan.py)

Followed the person's earlier rule in that session: no fallback for old reports.

**Not verified**: the exact modules holding each word list were found by grep only; the tasks may touch more files.
