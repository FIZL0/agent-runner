# B1274: a chat question answered with a button comes back after a week

Before (main's code): new check in tests/test_option_tasks.py (`answered_kept_b1274`): store a chat question,
queue an option with a tap, run asks.drop_option_tasks with now 8 days later, then queued_already:
`FAIL still answered after the sweep` — the sweep removed the option file and its .queued claim, so nothing
remembered the answer and chat_question.tapped returned False (the card came back).

Fix: option_tasks.drop writes the key of a question whose tasks were queued to `option-tasks/answered.txt`;
queued_already reads that list when no option file is left. A file still present decides as before (so a
question stored again is open again). After: the same check passes; test_chat_question and test_asks pass.

Why F857's check missed it: F857 was about the spare brief (tests/test_spare.py); it never touched option
files or their sweep, so its check could not see this.

**Not verified**: the iFizBox c73 card itself on that machine's run (fixed by the store; c73's file is already
gone there, so c73 itself will show until answered once more — the list only holds questions dropped after this fix).
