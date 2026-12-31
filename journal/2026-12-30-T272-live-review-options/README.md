# T272: live check of B1297c with the real model

- Ran `review_item` with the real `model_ask` (feed model, after `state.init()`), temp log in /tmp, on two DECIDEs with no options.
- "Should finished task branches be kept or deleted after the merge?": rewrite, plain question, 3 options, one recommended, first answer (no refusal round).
- "What should the new project be called?": keep with "open": true, reason "only the person can choose the name".
- Both match B1297c; no code change needed.

**Not verified**: the refusal round (ask once more) live, as the model answered right first time; same-meaning option folding live.
