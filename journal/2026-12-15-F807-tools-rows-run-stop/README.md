# F807 Tools page from the lab

- Cherry-picked 55d905083 (lab/20261214-211522). One conflict in 130-tools.js: took the lab side, then removed the lab-only hooks main had already dropped (labNo/labToolsNow, labRan/labToolRan, labToolsNote, labreset).
- Page suites pass: device_page(_forms), page_css/js/logic/copy, tool_buttons, tool_page, tools_page, tools_terminal, tool_terminal_frame, shared_tools.
- Looked at shots at 390 and 1280 with a small local server (build/f807_serve.py: lab plus a fake /tools): rows fold, device row opens with its buttons, Terminal row opens; no sideways overflow. (test_tools_page's own shots show "The lab has no /tools" as the lab serves no /tools; already so on main.)

**Not verified**: Run typing into a live ttyd terminal popup and Stop's Ctrl+C reaching it (no ttyd session in the shot server); Launch/Tailscale/Needs-you Run buttons not seen in a shot.
