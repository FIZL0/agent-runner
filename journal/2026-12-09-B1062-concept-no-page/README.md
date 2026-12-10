# B1062 A concept card with no frame and no link

Reproduced: main's `conceptQuestionHTML` draws only the buttons for a concept need with an https page but no kept
copy (K18 on iFizBox, filed before F719): node output `<b>A</b>` (the link needed `n.link`, never set on needs).
Main's `artifact_refusal` also took `--artifact /concept/K5` with no kept copy.

Fix:
- `ui_model_concept.concept_page_link`: unframed CONCEPT item gets `pagelink` (its url, or the https link in its
  line) or `nopage`; set in ui_model_queue.
- 140-plan.js: link shown from `pagelink` (Open the options page); `nopage` shows a line and
  "Ask the chat to republish the page" (data-about="republish:K…", 182-send.js opens a concept chat with REPUBLISH_ASK).
- done_refusals: `--artifact /concept/<id>` refused without a kept copy. `plan concept` already refused no link.
- Test: tests/test_plan_concept.py test_concept_no_copy_b1062 (passes after).

Person's note about the Tools page naming ryha's ssh host: filed as F725, not done here.

**Not verified**: the live iFizBox card on ryha (another machine's run); covered by the node render of the same function.
