# B1244 (and combined B1233)

## B1233 Control chat shows the terminal, not message bubbles
Looked at how a chat is drawn: every chat and slot shows the real session in #feed (F114, ttyd/xterm.js in
agent_runner/page/090-chats.js; session_frame.py serves it). The Claude Code TUI lines ('❯ done', 'bypass permissions on',
'Churned for 11s') are what that design shows for every chat, not a fallback; bubbles exist only in Talk (080-talk.js).
So "should show as chat" is a product choice against F114, not a detection bug. Blocked with a DECIDE.

## B1244 Last line under the chips at the session's end
Place code: feedPlace/feedSpot (020-chats.logic.js:70) put the frame by `.dockwrap` height and FOOT_ROWS. Reproducing needs
a live session at its end drawn in chromium (ttyd + a CLI whose last screen ends 'Sautéed for 54s'); no harness here does
that (test_web_live checks page text and node logic only; B1237 stopped on the same lack). A guessed change to feedSpot
without a failing check is not allowed for a bug task, so blocked.

**Not verified**: both bugs not reproduced: no way here to drive a real session in a headless browser (needs a ttyd
session harness, which is its own tooling task).

## Reopened after T218 (session shot harness)
Ran `SESSION_SHOT_DIR=/tmp/b1244 python3 tests/test_web_session_shot.py` on main (0664ad723, nothing changed on this
branch): a scripted session through real ttyd in headless Chromium at 390 and 1280. At both widths the end line
'✻ Sautéed for 54s · done' stands above the chips (check "the end line stands above the chips (B1244)" passes); the
390 shot shows the line, then Bypass/2 agents chips, then the box. So the bug does not reproduce on the current build:
likely fixed by B1237/B1236 work that landed meanwhile. No code change; T218's test already guards it, so no new test
file.

**Not verified**: the person's own phone/browser with a real Claude session (scripted session here); left to them.
