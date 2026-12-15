# B1157: a control reply's DECIDE lines with no option-tasks file still ask

(The folder journal/2026-12-14-B1157-merge-health-commit-block is an older, different task that had this id.)

## Why F645's check missed it
F645's check ran `run ask`, which writes the option-tasks file itself, so it always had a file. Then B1076 made the
file the only source of a chat's question. Nothing tested a reply that ends on DECIDE lines when the chat forgot to
write a file. That is what happened in sa-local-runner control 24 (3 questions lost). B1076's own test
(`test_no_decide_line_b1076`) even checked that such a reply asks nothing.

## Reproduced
New test `test_no_file_decide_lines_b1157` in tests/test_chat_question.py: a reply ending on two DECIDE lines with
brackets, and no file written in that turn. On main's code it failed:
`2 FAILED: each DECIDE line asks, with its buttons / Needs you rows`. After the fix it passes.

## Fix
`chat_question.file_asks`: if the turn since the person last spoke wrote no option-tasks file, has ended (it is not
waiting on a tool), and its last reply ends on DECIDE lines with options, those lines ask (`asks_of`): one card each
under Needs you, with buttons. A turn that did write a file still asks only what its files ask, so short DECIDE lines
that restate a file's question (B1129) do not add copies. A DECIDE line with no bracket, or one quoted above other
words, asks nothing.

Tests that encoded B1076's "a DECIDE line alone asks nothing" now expect it to ask: test_chat_question (test_none,
passed_by), test_chat_question_need (badge), test_web_chats_answer (badge before the tap; after the tap the badge clears
and it is off Needs you), test_web_question, test_web_chats_harness.

## Not verified
- A live control session that forgets the file. The check uses transcript fixtures and the fake-model harness chat,
  because a real session would cost a real chat.
- A tap on such a question has no stored tasks, so it sends the answer to the chat, the same as a file with `[]` options.
