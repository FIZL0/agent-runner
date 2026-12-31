# T277 Cross-provider chat UI matrix

Did: `_session_shot.provider_screens()` holds a screen per provider (claude, codex, copilot, gemini, antigravity, ollama):
its turn's end and a busy screen with two queued messages, its model chip words, and whether the session draws queued
messages itself. `shoot(..., model=)` puts the model on the stubbed chat; the probe reads the chips row's words.
`test_provider_matrix` in test_web_chats_harness.py shoots each provider at 390 and 1280 and checks: drawn, end line
above the dock, model chip, queued messages drawn once (session for Claude, band otherwise), and compares the shots'
dock geometry to Claude's.

Tried: comparing the frame's bottom too failed for every non-Claude provider: on purpose, Claude Code's prompt and
footer go under the dock; dropped from the comparison. Antigravity's first busy line ("Working (esc ...)") was not seen
as working, so no band; fixture now uses "Working…", the form the page reads.

**Not verified**: the screens are hand-written from each CLI's known look, not recorded from live sessions (no live
logins used); pixel-by-pixel comparison was not done (contents differ per provider); geometry compared instead. Cards,
new chat, chat switch transitions and questions are covered per provider only through the shared page, not per case.
