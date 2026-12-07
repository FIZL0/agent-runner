# B1018 + B1029: frame any Needs you item's local page copy

- Reproduced with a new test in tests/test_ui_model_concept.py (test_page_frame_any_label_b1018): on the base code a
  CONFIRM with a claude.ai url, a BLOCKED item whose url is the run page's /concept/chat1600bbdd7?t=… link, and one with
  the url only in its words all got no frame (3 FAILs); the [h/l] CSS check failed too.
- Fix: concept_frame sends every non-CONCEPT item to decide_frame; decide_frame matches a url ending in /concept/<ID>
  to <ID>.html directly, else the <ID>.url files as before; with no url it takes the first url in the item's words.
  A framed card already hides the Open button (070-plan.js), so Open no longer goes to claude.ai; "Open in claude.ai"
  stays only inside the full page view.
- 189-lazy.css: no [h/l] hint on any role=group inside a `.need` card.

**Not verified**: the live F686 card in a browser (the run's real snapshot was not drawn); covered by the model test.
Runner Home: it draws the same snapshot rows, not checked separately.
