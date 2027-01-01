# F930 Needs-you card icons

Chat icon now a speech bubble (new I.chat in 010-shared.js; pitch cards already asked for I.chat). The three-dot menu and its Drop are gone: a trash icon button (aria-label/title Drop) sends need_drop directly (same control, same confirm rules as before). Any other acts and Open, formerly in the menu, show as quiet buttons below. Tests updated in test_web_home.py/test_web_needs.py.

**Not verified**: no screenshot of the live card taken; the node-driven render tests cover the markup.
