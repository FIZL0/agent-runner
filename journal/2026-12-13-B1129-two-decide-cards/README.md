# B1129 Control chat DECIDE cards missing (chat c254)

Read c254's transcript (.runner/harness-sessions/215d86f2-….jsonl). Two causes:
1. The first answer (entry 97) wrote both option-tasks files and both questions were read, but the person's message
   came 3 s later and cleared them; the second and third answers (115, 129) asked the same two DECIDEs again in words
   without writing the files again, and since B1076 only a write in the current turn asks: no card, nothing to file.
2. Each chat row carried only one question (`ask` = last of `file_asks`), so `chat_needs` gave one Needs you row even
   when two were open.

Before (main): new test `test_two_decides_b1129` FAILED: "the turn that wrote the files: two Needs you rows",
"a later answer asking them again: two questions" (file_asks on the real transcript at 115 and 129 gave []).

Fix: `file_asks` also takes the DECIDE lines the last answer ends on when an option-tasks file on disk (not tapped)
asks the same question (a stable id from the file's path, so a filed one stays matched); rows carry `questions`
(all open ones) and `chat_needs` makes a row per question.
After: the test passes; the real transcript gives both questions at 97, 115 and 129.

Not verified: the live run page's cards in a browser (covered by /live's asks via file_asks, not screenshotted);
filing at session close runs through `control_settled.to_file`, which reads file_asks — not run against a live close.
