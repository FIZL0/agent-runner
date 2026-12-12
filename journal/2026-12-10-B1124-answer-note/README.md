# B1124 answer note worded as context only
- Changed test_option_answer_note.py to expect the new wording; it failed on main ("bug1: the answer goes as its own turn").
- option_tasks.answered_note now says "Background, no reply or action needed: the person tapped ...";
  ui_model_chat.chat_to wraps the notes with "Do not act on this note; answer the message that follows." Test passes.
- The note itself carries the instruction (the brief/control brief file was outside this task's files).

**Not verified**: a live control session's behaviour on the new wording (model behaviour; no live session here).
