# T92 Screenshot of a Tools card whose web page is in use (F762's skipped check)

- `shot.py` here serves the lab (tools/lab.py, the real page files) with `/tools` answered by three runner.toml tools:
  one `in use`, one `running` and one `stopped`, to compare. Then it takes one `run shot` at the width you give.
- Shots: `in-use-390-dark.png`, `in-use-390.png`, `in-use-1280-dark.png`. No sideways overflow at any width.
- What they show: the in-use card says "Web page http://…:8123 · in use, started outside the runner" in the green
  `v-ok` colour and has only **Use**, no Start or Stop. That matches F762's intent. The text wraps neatly at 390.
- Failed first: with no `--wait`, some shots showed "Could not reach the run page to read the tools". The page loads
  twice, and the first `/tools` fetch can lose that race. `--wait '[data-k^="pagestate:"]'` holds the shot until the
  10 s refresh has drawn the card. This is only in the lab; I did not chase it further.

**Not verified**
- The card for a real port held by an outside process, in a live run: these shots use a made-up `/tools` answer. The
  server side (`devices.page_state`) is covered by tests/test_tool_page.py.
