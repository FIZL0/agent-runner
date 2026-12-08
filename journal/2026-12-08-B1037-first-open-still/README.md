# B1037 an old chat opened for the first time stays still

- Reproduced: tests/test_web_chat_still.py, extended with a first-ever visit (600x844 and 1280): dock top 398 at first paint vs 548... before the fix the card came only with /live (FAILED both checks on main's code).
- Fix: the snapshot's chat rows carry `about` (session_now.chat_about), and chatTaskLive draws from it when the browser kept nothing; /live still wins once it answers.
- After: first == live at both widths.
- Tried: also checking that the card's own minimize leaves the dock top still on a first visit; it does not, by design (B1024 keeps the words still instead), so that check was dropped.

**Not verified**
- The terminal frame's swap into the history was not measured: needs a real ttyd frame and history in a headless harness; filed as a follow-up.
- Cost of chat_about per chat row in every snapshot (closed chats too) was not timed.
