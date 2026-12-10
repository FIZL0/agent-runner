# F730 Settings: [models] sizes as two pickers
Replaced the raw table box of [models] sizes with Simple and Complex model dropdowns (opus, sonnet, haiku,
provider models when a provider lists `models`, the current value) and Not set, which drops the key.
Picking drafts the table through draftSet, like the kinds rows. Test: tests/test_page_settings_sizes.py (node driver).
Providers in S.set.providers carry no model list today, so only `p.models` if ever present is used.
**Not verified**: the look in a real browser (no screenshot taken; the node test checks the markup only).
