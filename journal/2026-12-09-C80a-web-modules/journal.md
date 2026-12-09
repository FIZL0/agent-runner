# C80a web parts to modules
Made web_urls, web_pick, web_session, web_acts, web_terminal normal modules with their own imports; web.py star-imports
them (so `web.X` still works for the exec'd parts and callers) and PARTS lists only the rest. Names still in exec'd parts
(home_port, fell_back, ttyd_install_cmd) are reached by a late `web` import. test_control now patches web_session.
Tried: AST undefined-name check on the five files: clean.

**Not verified**: none (full gate run by done)
