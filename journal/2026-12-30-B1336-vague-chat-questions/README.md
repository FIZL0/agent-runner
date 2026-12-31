# B1336 vague chat questions

- Before (main): new test `test_vague_b1336` in tests/test_web_question_chat.py failed on main:
  `AttributeError: module 'agent_runner.chat_question' has no attribute 'vague'` — nothing refused or flagged
  'Should I switch it?' and no card carried the paragraph before the DECIDE line.
- Fix: `chat_question.vague` (leans on it/this/both/that, no name, under 3 words of its own) — `plan ask` refuses it
  (exit 3, rule message telling the chat to name the project); reply-read questions carry 'vague' and 'context'
  (`lead_paragraph`: the paragraph just before the first DECIDE line), passed into `chat_needs` rows; Home's chat
  question card (page/050-home.js, where that card actually lives, not 030-shared) shows the context under the question.
- After: the same test passes; test_option_tasks needed its own 'Keep it?' example reworded (the rule refused it).
- Not verified: a screenshot of a live card with context (no live chat question fixture); the card's HTML change is one line.
