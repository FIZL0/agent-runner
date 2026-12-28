# F858a unpause

Added `agent-runner unpause` (cli.cmd_unpause -> cmds.cmd_key --off), listed it in top-level help, corrected pause words (freezes agents; Windows holds only steps). cmd_unpause lives in cli.py to keep cmds.py under 1500 lines. tests/test_unpause.py checks the same key is sent.

**Not verified**: against a live run (mocked send_key in the test).
