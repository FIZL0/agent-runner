# T252: real no-change comment check (B1271)

Opened throwaway issue FIZL0/agent-runner#19, ran `issues.answer(...)` through real `gh` (trust mode,
no commit) with a ticked line that holds the task's instructions (SKEPTICAL text) and a reason after ' — '.
GitHub took it: the issue closed with the comment
"Task B9999 closed with no code change. Why: not a bug: already works as described" (no instructions leaked).
Not-trusted mode (`gh issue comment`) not run live; it differs only in the gh verb.

No code change.

**Not verified**: the untrusted path (comment without close) on a live issue; same message, covered by tests.
