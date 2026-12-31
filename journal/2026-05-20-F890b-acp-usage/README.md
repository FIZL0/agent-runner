# F890b: usage and limits over ACP

New `agent_runner/acp_usage.py`:
- Copilot premium requests read with `gh api --hostname <the Copilot CLI's host> /copilot_internal/user` (the host comes from ~/.copilot/config.json; on this machine a GHE.com login, read 82% used). Codex rate limits come from the newest `rate_limits` in ~/.codex/sessions, and Antigravity pools from `agy usage`.
- The rows are cached in <notes>/acp-usage.json and refreshed in the background every 10 min. They only show when the project's [models] or its fallback names copilot, codex or antigravity. `ui_model_snapshot.usage_rows` adds them after Claude's session and week rows, so the Status page's Usage card shows them.
- A plan read at 100% with no overage allowed is marked capped till its reset, so new tasks wait or start on the fallback.
- acp.py: an error reply that reads as a quota is written to the transcript the way Claude Code writes a usage-limit error. The existing reap path (cap_text → after_cap) then marks the provider capped and takes the [models] fallback, or waits for the reset when there is no chain. A turn where the agent says nothing for `--quiet` s (30 min by default) ends the session instead of hanging.

Tried: the first test expected "no chain: capped". With no chain, fallback_due does not mark a cap, and the task waits for the reset as before. I changed the test to match.

**Not verified**
- The live run page showing the Copilot row: the run serves the main checkout, so this branch's code is not live until it merges. On this machine `copilot_usage()` returned the real row (82%), and the snapshot path is tested.
- The real Copilot quota error text: I could not trigger one, so a fake agent's 429 stands in for it.
- Codex and agy: there are no Codex sessions and no agy on this machine. Both are covered by fixtures only.
