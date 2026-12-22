# T185: live Haiku review of a real ask

- Ran `review_item` with the real `model_ask` (after `state.init()`) on a jargon DECIDE item, temp log.
- First try failed: `need_review` imported `C` from `agent_runner.config`, which has none (it lives in `state`),
  so every real review failed silently ("no usable verdict"). Fixed both imports to `.state`; added a test.
- Second try: Haiku answered valid JSON, action rewrite, plain question, two options with one recommended; logged.
- Seen: the rewrite drops the `DECIDE:` prefix and the old `[y/n]` options (not parsed as options: no spaces around `/`).
  Left as is; F830b wiring should decide whether the prefix is kept.

**Not verified**: a close or keep verdict live (only one live call made, to save cost); review inside a running loop (wiring is F830b).
