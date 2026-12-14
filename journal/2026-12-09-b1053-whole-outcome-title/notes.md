# B1053 whole outcome title

Reproduced: new tests/test_outcome.py failed on main (outcome.asks gave the title cut at its first sentence via plan_concepts.short_title(…,200)).
Fix: outcome.whole_title/whole_titles keep the whole line (minus | fields, noisy asides, bold, quotes); asks uses them. Views already shorten one-line titles themselves (B793b).
ui_model_queue.py left alone: needs_rows passes the title through unchanged, so the open card gets it whole.

**Not verified**: the opened card in a browser (no outcome item in the demo project to open); covered by the server-side test only.
