# B1275 chat question keeps bracket answers with no tasks

- Added test_bracket_answers_b1275 in tests/test_chat_question.py. On main's code it FAILED:
  "both answers, once each" and "bracket order, then stored extras" (only the options-dict names showed, No was lost).
- Fix: chat_question._file_question takes the question's own bracket answers in order, then any stored option the
  bracket lacks, deduped ignoring "(recommended)" (the marked copy wins). After: the suite passes.
- An answer with no tasks goes to the chat as a plain reply via the existing path (as 'Keep it': [] already did in B1061's test).

**Not verified**: the live iFizBox c121 card by hand (the test reproduces its stored file's shape).
