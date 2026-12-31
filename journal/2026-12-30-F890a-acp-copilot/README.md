# F890a: ACP session core on Copilot

ACP client written in Python (`agent_runner/acp.py`, runnable as a script), not as `acp_client.mjs`: ACP is
JSON-RPC over stdio, the standard library does it, and the tests drive it without Node. No .mjs file was made.

What it does: starts `copilot --acp [--model X]` in the worktree; first prompt = brief file + prompt file; each
stdin line (a tell) is the next prompt; `session/request_permission` goes to the git fence (`run fence`) and is
answered allow_once / reject_once (never "always", so each call is fenced); after a turn with a denial Copilot
ends the turn as cancelled, so the client sends a next prompt saying what the fence denied (at most 5 times);
`--resume` loads the agent session id kept in `<notes>/acp-sessions/<sid>.json` (session/load; replayed updates
are not written again); transcript in `<notes>/harness-sessions/<sid>.jsonl`, Claude-shaped, so the Harness
backend's find_transcript/entry read it. API key: never calls `authenticate`, notes any API-key method as
refused, and drops every `*_API_KEY` variable from the agent's environment. Ends on the slot's end mark
(`run finish`/`run ask` in its shell), idle, or stdin closing.

Routing: `[run] acp = false` (new setting, words in setting_words); `slots.backend_for` picks the ACP backend for
`copilot:<model>` when it is on, which covers code and fix sessions. Control chats and the feed stay on the harness.

Checks run:
- tests/test_acp.py: fake ACP agent: brief, tell, fence deny of git push (real `run fence`), allow of git status,
  transcript shape and usage, resume by session/load, unknown resume fails. Passes.
- Real Copilot 1.0.129 on this machine's login, via acp.py directly in a temp slot: a file write and a
  `git push origin HEAD` were both denied by the fence, the client told Copilot, it reported both denied; usage
  came through in the transcript.
- test_config, test_settings, test_setting_checks, test_settings_bar, test_web_settings, test_slots pass.

Tried and failed: first real run had no follow-up after a deny, so Copilot just stopped ("Operation cancelled
by user"); fixed by the re-tell prompt.

**Not verified**
- A whole D task through the runner with `[models] code = 'copilot:<model>'` and `[run] acp = true` landing end
  to end: needs a run of its own on a scratch project with this config, beyond one session's time; the parts
  (backend routing, real Copilot session with fence) were checked separately.
- `--model` names: the real run used Copilot's default model (no name); a named model was not tried.

## Second session
Brought the wip work onto current main (setting_words merged with --3way). Review: a call with a `cmd` key of any
kind is now fenced too. Left as is: reject falls back to reject_always (a stronger deny, still safe); a finish
mid-turn ends the session only after that turn; all copilot: sessions on backend_for go to ACP (control/feed use
other paths). The end-to-end D task check remains not verified (see above).
