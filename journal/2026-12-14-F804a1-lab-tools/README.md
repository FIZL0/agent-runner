# F804a1 Lab fixtures for the Tools page

- Applied the Tools parts of keep-20261214-224507.patch: 064-lab-tools.logic.js, 134-lab-tools.js, hooks in 130/131/132.
- 130-tools.js conflicted with F807's new layout (toolSec sections, toolTurn): kept F807's code, added the lab note and the labreset click.
- New tests/test_web_lab_tools.py runs the logic in node. test_tools_terminal.py passes.
- Ran `run shot` of tools/lab.py `/?t=lab#tools` at 390 and 1280: example devices, runner.toml tools, a login. At 390 the shot reports span.v-bad at 432px: the Staging site's status line, which the row already cuts off with an ellipsis.

**Not verified**: presses on the page by hand in a browser (only the logic is tested, in node).
