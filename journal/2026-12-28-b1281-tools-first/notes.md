# B1281: an agent tries what a tool can do before the person is asked

## Why by_tool let the iFizBox checks through
- `outcome.by_tool` ran once, at filing: when its `plan add` failed (another project's plan is not the runner's own
  `c`, or a refusal) the check went on the by-hand list and was marked settled; nothing ever tried it again.
- `settle_hand` and `resort` never asked `tool_for`: `needs_hands` and `machine_checkable` count any iPhone or iPad
  as a person's (device_of without tools), so the iPhone 15 Pro checks (B745, B764, B766, B768) stayed.
- An iPad check (B757) matched no tool at all: `tool_for` only sent phone words to an iPhone tool, never to the simulator.
- Why F851's check missed it: its test configured no [run.tools], so "only the iPhone ones are left" was the
  expected result; it never asked what happens when an iPhone tool exists.

## Fix
- `outcome_triage.tool_pass`, at every settle: landed checks a [run.tools] entry can run go through `by_tool`
  again (a failed plan add retried next time; a check saying "tried ..." stays with its reason).
- `needs_hands` takes the tools; the re-sort rule is bumped to B1281 so saved lists are sorted again once.
- `tool_for`: an iPad check (or an iPhone one with no phone tool) goes to a simulator/iPad tool.
- `outcome.blocked_tool_refusal` + `done_refusals`: `done --blocked "CONFIRM:/BLOCKED: ..."` a tool can settle is
  refused unless it says what was tried; DECIDE is never refused.

## Before (main) / after
Test tests/test_outcome_tools.py on main's code failed (before-main.txt):
  FAIL the failed plan add is retried; tool checks leave ... FAIL four check tasks for an agent on a tool, got []
  FAIL queued at the next settle; AttributeError: no blocked_tool_refusal
After the fix every check in it passes; test_outcome_triage, test_outcome_resort, test_task_outcome, test_done pass.

## Not verified
- The live iFizBox list on this machine was not re-sorted by hand here: it re-sorts on its runner's next settle.
- Logins/ssh/MCP words are not matched to a tool: only [run.tools] entries are (no reliable way to map words to them).
