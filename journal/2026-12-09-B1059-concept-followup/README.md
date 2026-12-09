# B1059: a control question about a concept filed as its own follow-up

Reproduced: tests/test_control_ask.py on main's code fails (before.txt): the K48 question with
labelled options "A: tap a card..." was taken as a question of its own by B1030's `concept_pick`
(only bare "A"/"Option B" counted as the concept's pick), so F703 was filed.

Fix (option_tasks.py):
- `concept_pick` accepts labelled options ("A: ...", "B — ...").
- `concept_about` also finds a concept by its page link (/concept/<id or page name>) in the question;
  a question carrying the link always rides on the concept.
- `concept_followups` / `settle_followups` / `settle_now`: open control follow-ups whose question is about a
  concept answered since are dropped as settled; `close_controls` calls `settle_now` each look.

After: after.txt passes; whole gate passed.

**Not verified**: the live run settling F703 itself (it happens on the run's next close_controls look after merge).
