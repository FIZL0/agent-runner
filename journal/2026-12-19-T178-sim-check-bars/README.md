# T178: check B1130 on the iOS simulator

Simulator: iFizBox's `tools/ui-sim.sh` on omarchy-desktop (iOS 27.2, iPhone 18 Pro device, Safari), run page over the tailnet URL.

## What I did
- First boot: `open` timed out twice (springboard not up, black screen); `shutdown` + `boot` + 60 s wait fixed it.
- 03: run page Home loads fine.
- 05–07: the working agent's chat (this task's own). Only the brief showed plus "Connecting to the session…"; swipes did not scroll the chat at all, so hide/show could not be seen there. The pill stayed on "Connecting" for the whole check.
- 09–11: an old chat ("why did it stall? is"). Loaded with no jump (08/09). Scroll up (10): top bar, the Tasks panel, the model chip and the bottom bar all go, the reply box shrinks to one line. Scroll down (11): they all come back. PASS.
- 12: menu drawer opens fine.

## Not verified
- Bars hiding in a chat *while an agent works*: that chat would not scroll (content short, live session stuck "Connecting to the session…"). Possible bug, worth a look.
- Decision card sideways jump, concept pick list, approval page: Needs you was empty, no decision card or concept open on this run.
- Settings dropdown: did not find the way to Settings from the phone drawer by tapping; ran out of the time box.
