# T113: live check of the leftover/<ID> path (commits plus uncommitted files)

- Reused T111's example project (/tmp/t111demo: slots 1, retries 1, sonnet), added F10: commit a.txt by plain git,
  leave b.txt uncommitted, end without `done`. Ran this worktree's code on the person's Claude login.
- Result (run.log here): "left 1 file uncommitted (b.txt); saved on leftover/F10", pushed, and "back in the pool
  (retry 1 of 1)" — so the leftover/<ID> save works live. But in the same second F10's commit merged as part,
  F10 ticked and F10a was filed; F10a's session brought b.txt over from the saved work and landed. leftover/F10
  stayed (local and origin) after that. Filed B1134 (one path only, drop leftover once landed).
- Stopped the run (`run stop --force`).

**Not verified**: the block under Needs you after the last retry: on this path the retry turns into a follow-up
task that succeeded, so it was never reached; it is also covered by B1117 for the no-commit path. Not spending
more sessions on the subscription for it.
