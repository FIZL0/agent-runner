# F831 Filtered by the review fold

- ui_model_need: snapshot gains `need_filtered` (need_review_sweep.filtered of this project, as rows: what, reason, before, after).
- 011-needtries.logic.js: needFilteredFold renders a closed <details> under Needs you; 090-chats.js calls it after the list (one insertion, outside the listed files: there was no other hook).
- tests/test_need_review_filtered.py: logged close+rewrite+keep -> two rows with reasons; node renders the fold.
- run shot 390 of the fold with page CSS: overflow none.

**Not verified**: live check that the Needs you list shrinks across projects after one sweep with the real model (F830b's skip): needs a real model call on live projects; not run unattended to avoid closing real asks.
