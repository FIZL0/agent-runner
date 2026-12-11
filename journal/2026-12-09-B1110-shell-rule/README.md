# B1110 shell rule for task agents and subagents

- Reproduced: tests/test_shell_rule.py failed on main (rule missing from SAFE_SHELL, fence let `rm -f $S/x` through).
- Fix: SAFE_SHELL (task prompt + guide) now says absolute paths, no shell variables, and to pass the rule into every
  subagent prompt; the slot's git fence (PreToolUse hook, tools.fence) denies rm/mv with an unquoted-or-double-quoted
  `$VAR` argument, telling the agent to use a literal absolute path. Subagent tool calls go through the same hook.
- After: the test passes.

**Not verified**: a live Claude Code session hitting the hook (the unit test calls `fence` directly, as the hook does).
