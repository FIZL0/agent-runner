# F793 Needs you items with the same cause are one card
- outcome_triage.fold_same_cause: BLOCKED/CONFIRM/DECIDE items (no option buttons) of one label are the same cause when one names the other's id, or what they ask (up to its reason) shares a three-word run or 60% of its words. The later is folded into the first: 'folded' on the row and a note in its detail.
- ui_model_need: needs_rows wrap folds; answer wrap sends the same answer to the folded items, so they reopen with it.
- Test: tests/test_web_needs.py test_same_cause_one_card (the lumen billing pair).
- Decided: the page shows the folded item as a note in the card's detail; no new page part (files on the line were the module and the test).

**Not verified**: on a live run with the real lumen asks (their exact wording is not here); the heuristic may miss differently worded causes.
