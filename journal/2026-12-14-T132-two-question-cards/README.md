# T132: look at two question cards on the run page (check left by T126/B1129)

What I did
- Live run page (127.0.0.1:33177 snapshot): no chat ends on two file-written questions now (only c192, c235, c250 have one each), and c254's last answer writes no option-tasks file, so the live page cannot show the two-card case without posting into the person's chat. Not done: their chats are not mine to write in.
- Instead drew the real page (web.page_html, every page part) in headless Chromium at 390 wide with a snapshot holding the two rows chat_needs gives for c254 (dead forwards; close K54), as main's code gives them since B1129 + B1150 (tests/test_chat_question.py covers that data side).
- Added tests/test_web_two_questions.py: two cards under Home's Needs you, in order, two options each, nothing sideways. Picture: two-questions.png here: both cards show, each with its options, answer box and Send.
- Reading chatNeedCard I saw the two cards share one typed-answer box key and one pick hold (both keyed by chat only): filed B1151 (low).

**Not verified**
- The cards on the live, running run page: no live chat holds the two-question state, and making one means writing into a person's chat.
- The "ago" line reads oddly in the picture only because the fixture's time is 1.
