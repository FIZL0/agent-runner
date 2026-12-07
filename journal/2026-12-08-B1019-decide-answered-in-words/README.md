# B1019: a DECIDE answered in words closes its card and leaves Needs you

- Reproduced: `test_answered_in_words_b1019` (tests/test_chat_question.py) failed 4 checks on main's logic
  (before.txt): an answer in own words was "passed by" (B965) and filed under Needs you; an answer typed as
  'About your question …' kept the card open. after.txt: all pass.
- Fix in chat_question.py:
  - `answers`: besides an option name or yes/no, a reply sharing a content word with the question or its options
    (and not ending on '?') answers it, so `passed_by` no longer keeps/files it. A reply on a new topic still passes it by.
  - `ask`: an 'About your question …' message whose words start with an option name or a yes/no (not a question back)
    answers it: the card closes.
- Also fixed in B1015's `restates`: it only looks at the newest answer's question (it wrongly closed a question
  after an about-message naming its option).
- Not done: "the item is otherwise gone" (settling a chat DECIDE when the item it names leaves the plan without a
  plan command). chat_settled already settles on confirm/approve/change/revise/shelve/drop; left as is.

Next: if the word overlap closes questions the person only remarked on, require two shared words.

**Not verified**: the real sa-local-runner control 10 transcript (not on this machine's checkout); checked with
transcripts built in the test.
