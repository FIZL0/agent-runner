# T204: run B1217's skipped check (trust dialog)

This desktop has Claude Code 2.1.356, which shows no trust dialog. omarchy-desktop (`ssh omarchy-desktop`) has 2.1.353, which does.

On omarchy-desktop, in tmux, with fresh git repos in /tmp:
- /tmp/t204a with no trust entry: `claude` showed "Trust this folder? ... No, exit / Yes, I trust this folder". So the dialog still shows there.
- /tmp/t204b, after running the `trust()` function taken from this repo's `agent_runner/slots.py`: `claude` went straight to the prompt with no dialog.

So B1217's pre-trust works on the version that shows the dialog. I removed the temp dirs. The two trust entries stay in ~/.claude.json there; they are harmless. A backup is at /tmp/t204_claude_json.bak.

**Not verified**: a full agent-runner hidden slot on omarchy-desktop. That machine has no agent-runner checkout with B1217 (its runner is somewhere else). I tested the exact function a slot calls before launch instead.
