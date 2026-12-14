# B1113 web_lanes.py imports renamed modules

agent_runner/web_lanes.py does not exist on main: it comes only from F773 (unmerged, branch task/F773). The ImportError appears only once F773 is merged on top of C90a. No fix is possible on this branch without F773's code; noted F773 to import branch_queue, and blocked with --after F773.

**Not verified**: the crash itself (F773 not on main).

## Reopened after F773 landed
F773 landed with `from agent_runner import branch_notice as N, branch_queue as lanes`, the renamed modules. Checked on main: `python3 -c "import agent_runner.web_lanes, agent_runner.cli"` prints OK, `./run --help` runs, tests/test_web_lanes.py passes. No code change needed.
Why obvious: the bug was one import line naming modules C90a renamed; that line is now correct on main, and an import of the module proves it.

**Not verified**: none (the before state, the ImportError, could not be recreated since the bad line never reached main).
