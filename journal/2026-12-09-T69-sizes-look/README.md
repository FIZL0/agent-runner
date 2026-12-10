# T69: look of the [models] sizes dropdowns (check F730 skipped)

- Drew the sizes field with the real page code (the node driver from tests/test_page_settings_sizes.py on a fake repo's settings), wrapped it in the page's own CSS in a row like Settings', and shot it with `run shot` at 390 (light) and 1280 (dark). Harness: mk.py here.
- Result: Simple and Complex dropdowns each with its label above; "Not set" and a picked "sonnet" read in full; at 390 they stack, at 1280 they sit side by side; no sideways overflow. Shots: sizes-390.png, sizes-1280-dark.png.
- Tried a CSS tweak (side-by-side, wider pickers) first, thinking the pickers were cramped; the shots looked the same and were already fine, so it was reverted. No change to the look.
- The gate failed on test_config "status prints the line": `run status` crashed with C None in watch_usage.claude_login_line, because C93 split watch_usage out of watch but left it off state.FAMILY, so `share` never set its C. Added it to FAMILY; test_config passes.

**Not verified**: the field inside the full live Settings page (real row and card wrappers) — shot with the page's CSS in a hand-made row, not the live run page; opening the native dropdown list (headless shots cannot open a native select).
