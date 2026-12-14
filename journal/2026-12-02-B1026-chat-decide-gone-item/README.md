# B1026: a chat's DECIDE settles once every item it names has left the plan

- Reproduced: new checks in tests/test_chat_settled.py failed on main's code (a DECIDE naming a ticked F60, or F60 and an archived F62, stayed).
- Fix: `chat_settled.all_gone` reads TODO.md and DONE.md; `settled_question` also settles when every named id is ticked (in TODO or DONE). An id the plan never had (e.g. H264) or one still open keeps the question.
- After: all checks pass.

**Not verified**: not watched on the live Home page with a real chat (the Needs you row path is covered by the unit check only).
