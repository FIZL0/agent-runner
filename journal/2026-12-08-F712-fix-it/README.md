# F712 Outcome card: 'Fix it' first

- outcome.buttons() now starts with 'Fix it'; answer_of maps it to FIX_ANSWER; close() with it queues a
  bug (B) task via `plan add B "<Fix title (id): seen, agent said, checks, idea, journal>" --after <id> --files <its files>`
  and closes the card. keep() now stores the task's files in the outcome record.
- Person's note mid-task: label is just 'Fix it', first and highlighted, no '(recommended)' text. The first answer
  is already the main button (ui_model_need.need_answers), so no mark is added.
- tests/test_task_outcome.py: test_fix_it (also the OUTCOME answer_argv path).

**Not verified**: the look of the card on the run page (no page change made; the first answer is the main button by existing rule).
