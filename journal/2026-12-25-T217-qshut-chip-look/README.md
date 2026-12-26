# T217: look at the B1242 answered-elsewhere card and chip

Did: render.py runs the page's own 090-chats_tail.js (closedCard, with the stubs of tests/test_web_question_closed.py)
and wraps its HTML in all of agent_runner/page/*.css; `run shot` at 390 wide, light and dark (shot-390*.png).

Seen: the open card says "Answered · 1 min ago" (or "Answered elsewhere" with no pick), a ✕ button, the question,
options greyed with the pick in bold and ticked (the "V" is the test stub's check icon, not the real icon). After
4 s it becomes a chip: question cut at 40 characters with "…", then " · No" in bold, fitting a 390 px phone. No
sideways overflow in either theme. Nothing to fix.

**Not verified**: a real live control session with a DECIDE answered under Needs you (none to stage here; the
feed path that fills FD.live.closed is covered by the existing tests, not by this picture); the real check icon.
