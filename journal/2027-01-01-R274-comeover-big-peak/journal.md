# R274 comeover big-peak contexts

Ran `agent-runner cost --files` on omarchy-desktop in comeover (92 sessions, 2926 turns).
File reads are 66% of tool-result tokens in context (~63.9M). Top: README.md 257 reads / 174 re-reads (9.7%),
other *.md 4.8%, ui-15.sh 4.5%, simulator.md 3.8%, design doc 3.8%, ACCESS.md 3.0%, iphone15.md 3.0%.
Exact-repeat commands add 6%.

Cause: long device/iOS sessions (B39 etc.) re-read the same large docs and scripts (README, design doc, device
notes, ui-15.sh) many times; each result stays in context and is resent every turn, so contexts pass 100k.
Not a runner bug: a comeover doc-size and habit issue. Fix: comeover's README/design doc are big; split or
trim them, and tell sessions in comeover's CLAUDE.md to read a section (grep -n '^#', then a range) once.
Filed as a follow-up on comeover (see below). No code changed here.

**Not verified**: per-session peaks of B39 itself (only project-wide totals read).
