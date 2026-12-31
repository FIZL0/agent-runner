# B1338: a question stored from another project's chat never reached Needs you

Before (main, live run): `.runner/option-tasks/agent-runner--the-lab-row-in-runner-home-s-settings-opens-th.json`
(19:40 Dec 30, no `item`) is in the store, and `./run needs | grep -ci "built-in lab"` printed `0`: the check fails on main
the way the person saw it. Cause: stored questions only become items when a chat *of this project* ends its turn on
them (`control.file_control_ask`); with `plan ask --project`, the asking chat is in another project, so nobody here files it.

Fix: `control_ask.strays`/`file_strays`, called (throttled, once a minute) from `fill()` on every control look: a stored
question with no item, not answered/queued, 10 min to 7 days old and not already a waiting DECIDE, is filed as an F item
blocked `DECIDE: <question [options]>`, committed, and its file gets the item id so a tap queues the stored tasks.

After: `tests/test_control_ask_stray.py` stores through the real `plan ask --project` from another folder and checks the
question shows under Needs you (fails on main: no `file_strays`; passes here), and is not filed twice.

**Not done**: the card in the asking chat (other project). That chat's card comes from its own last message; a project
outside its own store is not looked at. Left as the next idea.

**Not verified**: the live run picking up the old Dec 30 file: it is 7 days max, so it would be filed after this lands;
not watched live since the run must merge it first. The 10 min grace is a guess at "a chat's turn end has filed it by then".
