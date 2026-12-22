# T195: live check of F834a (approved concept's build obeys the "already chose" note)

Looked for a live case: searched every repo's plan/ under ~/repos and the harness session logs
for the F834a note text ("do not ask again which option"). It only appears in the F834a and
T195 sessions themselves: no concept has been approved since F834a landed, so no build
session has received the note and no loop commit of a taken answer has happened.
The unit test (tests/test_plan_concepts.py, F834a lines) still covers the note and the open build.

**Not verified**
- A live build session obeys the note: no approved concept exists yet to watch.
- The live loop commit of a taken answer: same reason. Re-check after the next concept approval.
