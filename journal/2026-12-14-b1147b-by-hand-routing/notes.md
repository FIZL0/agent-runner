# B1147b + F798, B1143, B1142: where skipped checks go

## F798 missing-resource rollup
- New module `agent_runner/outcome_limits.py`; `keep_by_hand` calls `rollup` after adding a task's checks.
- 3+ by-hand checks naming one missing machine (`windows-vm`, `apollo host`, `test host`) file one
  low-priority T task "Set up <it> so agents can run checks on it" carrying the checks; they leave the list.
  Later checks for the same machine join that task (no second task).
- Tried first: rolling up phones/watches too. It broke tests/test_outcome_triage.py (phone checks rolled into a
  setup task before triage). Decided: a device in a person's hand is not a setup job; its checks already show
  as one group under the device heading. Only machines (VM, host) roll up.
- Check: tests/test_outcome.py test_rollup passes; all tests/test_outcome_*.py pass.

**Not verified**: none.

## B1143 forbidden resources go by hand
- `outcome_limits.forbidden(c)` reads the rules file (`[run] rules`, AGENTS.md, CLAUDE.md) for "never start/run/
  use/boot … <name>"; a skipped check naming one goes on the by-hand list: a runner check is not moved onto the
  follow-up or the next try, a person check files no "Run the check … on <tool>" task, and rollup skips it.
- Before (code at F798's commit, without the fix), tests/test_outcome.py test_forbidden_by_hand failed:
  `FAIL not moved onto the follow-up`, `FAIL no task filed for the banned VM` (got a Run the check T39 … on
  Windows VM task), `FAIL both on the by-hand list` (got []).
- After: all checks pass; tests/test_outcome*.py, test_task_outcome.py, test_done*.py pass.

**Not verified**: lumen's own AGENTS.md wording not read (other project); the test uses "Never start windows-vm"
as the brief quotes it.

## B1142 one follow-up per skipped check
- Why B1016's check missed it: B1016 was dropped (replaced by F674) and its tests in test_task_outcome.py each
  replayed one task's own outcome; none ran a follow-up's outcome, so the chain (Run the check of Run the check
  of …) was never exercised. The chain comes from two places: the card's "Queue a task to check it"
  (check_argv) and F794's `by_tool` ("Run the check X … on <tool>").
- Fix: `on_done` sees the task's title is a check follow-up ("Run the check(s) …", also after "Next try at") and
  moves its skipped checks to the by-hand list; `by_tool` files no new task for one.
- Before (code at B1143's commit), tests/test_outcome_route.py test_follow_up_skips_again failed:
  `FAIL no card offering to run the check yet again` (got a card with "Queue a task to check it"),
  `FAIL no new Run the check task` (got "Run the check T39 (Run the check T26 (x) …)"), `FAIL both checks on the
  by-hand list` (got []). After: passes; outcome, task_outcome and done suites pass.
- Not covered: the R12 -> T9 -> T12 "Next try at" chain retrying one fenced edit (not a skipped check); B1147a
  already closes a chain after 2 tries.

**Not verified**: none for the check path.

## B1147b looser [run.tools] matching
- Before (code at B1142's commit), tests/test_outcome.py test_loose_tool_match with iFizBox's tools (iphone15
  "iPhone 15 Pro", iphone7, simulator "iOS Simulator") failed: `FAIL 'tap Play on the 15 Pro' -> iPhone 15 Pro`
  (got ''), same for 'iOS WebKit', 'Lite app', 'rotate the phone'; `FAIL each check is an agent task` got 3 want
  7; `FAIL none on the by-hand list` listed those 4.
- Fix in `tool_for`: a label's tail is a tool word too ('15 Pro', 'Simulator'); and a check naming phone, iPhone,
  iOS, WebKit, Safari or the Lite app (not Android/iPad) goes to the first tool whose name or label has iPhone.
  No iPhone tool: unchanged (phone stays by hand; tested).
- After: passes; outcome, task_outcome and done suites pass.
- Side effect, intended: `done` now refuses a --by device check like "rotate the phone" in a project with an
  iPhone tool (tool_refusal), telling the agent to run it there or say what it tried.

**Not verified**: not replayed against iFizBox's real by-hand list (another project's state); the test uses its
tool names and the brief's wording.
