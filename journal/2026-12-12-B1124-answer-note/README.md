# B1124 answer note worded as background

- Reproduced: updated tests/test_option_answer_note.py to the new wording; it failed on main's code ("bug1: the answer goes as its own turn").
- Fix: option_tasks.answered_note now says "Background, no reply or action needed: the person tapped ... Do not act on this; wait for their next message." The note itself carries the "do not act" line, so every path that sends it (ui_model_chat.chat_to, concept_asks) gets it; no change to ui_model_chat needed.
- Earlier wip/B1124 branched from an old main and its diff dragged unrelated reverts; started over.

**Not verified**: whether a live control session now ignores the note (needs a real Claude session; wording is the only lever).
