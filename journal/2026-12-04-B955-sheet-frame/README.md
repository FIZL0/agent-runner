# B955 details sheet frames a concept's page

reproduced: no. On this base (4a3ea8c0), needSheet already calls conceptQuestionHTML (F605, 6c9eda58), which draws
conceptFrame's 64px strip with a maximize button; the Concepts view's card (conceptNeedCard) uses the same needTap
(data-needopen), so both entry points open the one sheet built by needSheet; there is no second builder.

Did: added test_sheet_frame_b955 in tests/test_web_home.py (node driver built from NEED_DRIVER): a framed item's
sheet has the strip iframe and maximize button and no "Its page"; an item with no copy keeps the link; Needs you and
Concepts cards carry the same tap; no concept-named SHEETS entry. It passes with no code change.
Tried: first driver redeclared `out` (SyntaxError); fixed.

Next: the person tries a concept item's details sheet on the phone.

**Not verified**: no by-hand phone look at the sheet (headless test only).
