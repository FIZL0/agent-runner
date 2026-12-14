# B1085 confirmed concept drops chat question card
- Repro: new check in tests/test_chat_settled.py failed on the base ('a confirmed concept drops the chat question card'):
  options 'Go with A/B' are not a concept pick (option_tasks._PICK), so about_concept kept the card.
- Fix: chat_settled.concept_confirmed — concept found by id/link/title, options only picks (incl. 'Go with X'),
  and approved on its build item or concept/build settled since the question. chat_needs skips such rows.
**Not verified**: the real ryha opentennis c167 data (other machine); assumed the question names the concept's title.
