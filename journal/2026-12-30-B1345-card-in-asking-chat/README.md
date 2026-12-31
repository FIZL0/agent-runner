# B1345: the asking chat's card of a question stored with plan ask --project

The original chat's transcript (the "old built-in lab" question, Dec 30) is gone from ~/.claude/projects, so the
exact "no card" moment could not be replayed. A simulated transcript (Bash `plan ask --project`, its 'stored …: path'
result) does give a card on main. What fails on main is what the brief names: the card never looks in the store it
asked into.

Before (main code, `tests/test_control_ask_card.py` run on `git archive main`): 4 FAILED: the card counts {} tasks
(want {'Drop it': 1}); a tap says "Nothing to queue"; no task reaches the asked project's plan; the card stays open
after its option was queued there (tapped False).

Fix: `control_ask.note_store/store_of/add_there`: `chat_question._file_question` notes the folder of a question file
outside this run's store; `tapped`, `ui_model_chat.with_task_counts` and `option_queue` use that store, and a tap adds
the tasks to that project's plan (`plan add` with AGENT_RUNNER_REPO set to it).

After: the same test passes on this branch (all checks passed); stray, chat_question, ui_model_chat, option_tasks suites pass.

Slip: I edited the new test once with a python heredoc (against the rules); only that test file.

**Not verified**: the live run page with a real cross-project chat (needs a live chat in another project asking here);
the remembered store is per process, so a card read before a web-server restart is re-noted on its next read.
