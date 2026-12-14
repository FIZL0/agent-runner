# T132: look at two question cards on the live run page

What I did
- Read the live run page's snapshot (127.0.0.1:33177): `chat_needs` holds three chat question cards (c192 Part-landed card asks, c235 Time-based waits review, c250 Noisy Needs you outcomes).
- Screenshot at 390 (`needs-390.png`, 390x1700, no sideways overflow): all three drawn one under another in Needs you, each with its own answer buttons, Chat and close, and an answer box. No overflow, nothing merged into one card.

**Not verified**
- Two cards from the *same* chat answer (B1129's exact case): no live chat ends on two file-written questions now, and posting into the person's chats to make one was not mine to do. The two-at-once path is covered by tests/test_chat_question.py (test_two_at_once_b1129).
