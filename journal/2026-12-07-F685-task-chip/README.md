# F685 task card as a chip
Minimized task card (by hand or auto after 4s) now renders as a `chip tchip` (Tasks + count, data-tshow) inside the
session chip row (.schips) beside the model/working chips, instead of a full-width bar. Expanded card unchanged (opens over the box, with − and ✕).
When there is no chip row (no model, whole feed) the chip gets a .schips row of its own.
Tests updated (test_web_chats_task, test_web_question_chat).
**Not verified**: screenshot at 390/1280 with a live chat holding session tasks: needs a running harness chat with /live tasks; not built here.
Next: shot a live chat with tasks to confirm the row stays one line on a phone.
