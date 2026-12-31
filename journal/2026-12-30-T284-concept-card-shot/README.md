# T284: screenshot of a concept card in Needs you

Added `tools/concept_card_shot.py`: renders the page's own `needTap` (in node, via tests/_web.logic_js) for a concept
row (build task F78, concept K4) inside the page's joined CSS, to a standalone HTML file. `run shot` at 390px:
the card reads "Concept K4" in a purple chip, once; no "Feature F78"; no sideways overflow.

**Not verified**: a card on a live run page with a real concept waiting (none waiting on this run); the card markup
and CSS are the page's own, only the surrounding page shell differs.
