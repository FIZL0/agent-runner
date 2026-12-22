# T191: live check of B1201's model-unavailable detection

Ran a real Claude Code session on a model the account cannot use:
`claude -p --model claude-opus-3-9-nonexistent "hi" --output-format stream-json --verbose` (in /tmp).
It stopped with API 404 `not_found_error` and the text
"There's an issue with the selected model (claude-opus-3-9-nonexistent). It may not exist or you may not have access to it. Run --model to pick a different model."

Fed that session's real transcript (~/.claude/projects/-tmp/<sid>.jsonl) to `model_check.last_error`
(with `slots.entries` pointed at the file, since no run config was loaded) and `model_check.unavailable`:
last_error returned the text above, unavailable returned True. So the faked transcript in B1201's tests
matches what a live session writes, and `retry_due` would move the task to the default model.

Tried first: calling last_error directly failed (no config loaded: `C` is None in slots.backend).

**Not verified**: the whole loop retrying a slotted task end to end in a live run (would need a task queued
on a bad model in the real run); the detection and transcript shape, which were the gap, are verified.
