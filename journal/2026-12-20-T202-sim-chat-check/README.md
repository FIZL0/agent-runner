# T202 — B1219's check (chat message box placeholder) on the iOS simulator

Ran on omarchy-desktop's simulator via iFizBox `tools/ui-sim.sh` (simbox/x86sim; the device is an
"iPhone 18 Pro", iOS 27.2 Safari, which is what that tool offers in place of an iPhone 15 Pro).
The simulator was locked by another session at first; `run wait-for simulator` does not know it as a
shared tool, so I polled `ui-sim.sh state` until it was free (a few minutes).

Opened the live run page through Runner Home's tailnet link (agent-runner project), Home → Last chat (c285).

Result: **pass**.
- `t202-3.png`: the chat composer empty, placeholder "Reply to why did it stall? is…" shown alone.
- `t202-5.png`: tapped the message box and typed "hello typed words": placeholder gone, words drawn clean.
- `t202-6.png`: scrolled up: the slim box shows the typed words only, no placeholder over them.
- `t202-8.png`: right after tapping the slim box it opens out: words only, caret at the end, no placeholder.

The typed words were not sent; the draft stays only in the simulator Safari's local storage (drafts are
kept per browser, 098-chatdraft.js), so it does not reach the person's chat.

Seen on the side (not this task): in t202-3 the composer area showed a dark band with greyed controls
while the chat was "Loading…"; it was gone once the chat loaded.

**Not verified**: the empty-slim-box case (tap the slim box with no words, then type) — the simulator
tool has no way to delete text (`type` refuses control characters), so the box kept the earlier words.
Not on a real iPhone 15 Pro, by the task's own rule.
