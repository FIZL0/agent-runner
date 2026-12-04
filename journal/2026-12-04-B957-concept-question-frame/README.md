# B957: a chat question about a concept shows its page strip and a link

Next: open a chat that asks "which concept should be built?" and check the strip and the link.

## Did
- Reproduced first: `test_concept_question_frame_b957` (tests/test_web_home.py) failed on main's code: a question naming
  K12 with a claude.ai link (no local copy matched) drew only the plain "Open the options page" button, no iframe.
- Fix: `questionConceptItem` (024-questionchat.logic.js) finds the Needs you item the question is about (ask.concept,
  ask.need, or a K id in the question) when it has a framed page, and the card uses that frame: the same
  `conceptQuestionHTML`/`conceptFrame` strip with the maximize icon. `conceptQuestionHTML` (140-plan.js) now also adds
  an "Open the concept page ↗" link beside a strip when the question has a link (only chat questions set `link`).
- Test passes after.
- 024-questionchat.logic.js was not on the task's file list, but it is where a chat question picks its frame.

## Not verified
- No browser screenshot: checked in the node harness only.
- A concept with no item under Needs you and no local copy still gets the link button only (nothing to frame).
