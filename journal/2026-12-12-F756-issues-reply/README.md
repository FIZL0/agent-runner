# F756: [run] issues_reply = "auto" | "ask"

Added `issues_reply` (default auto). Under "ask", when an issue's task closes, watch_issues files a held task
blocked on the person (DECIDE) that shows the drafted comment; Approve posts it (close too under trust), Skip
posts nothing, any other answer is posted as the edited text (decision: the answer field is the Edit, since a
button cannot carry text). Book: `<notes>/issues.replies`; an approved answer that fails to post is retried.

Tests: tests/test_issues.py reply_ask (canned gh: auto posts at once; ask posts only after Approve / edited
text, nothing on Skip). Settings suites pass.

**Not verified**: the watch_issues loop branch itself against a live repo (needs a running run and GitHub
issue); covered only through the issues.py functions it calls.
