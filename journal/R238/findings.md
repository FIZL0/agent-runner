# R238: what wrote C117's draft into the main checkout

**Not verified:** the exact writer. Slot 2's session transcript and slot2.log no longer hold the C117 commands (no
reference to the main path + config files); the patch only shows a draft of config.py / config_hook.py.

Found:
- Timeline (run.log): C117 session ran in slot 2 from 15:27, resumed, finished 17:42; 17:52:47 the merge found uncommitted
  edits in the main checkout to files it changes. B1370 (stale_main.py) already saves and clears such drafts to
  `.runner/C117-stale-staged.patch`, which is why it is there.
- The fence (tools.fence, F102) denies Edit/Write outside the slot worktree, but for Bash it only checks git push,
  reset --hard, clean, checkout -- . . So a Bash command writing into the main checkout (cp/sed -i/redirect to an
  absolute path, `git -C <main> apply|checkout|stash|add`, a tool run with cwd in main) passes. That is the only open
  path for a task agent, so the likely writer is a Bash call of the C117 session (its patch is index-vs-tree, i.e. staged:
  a git apply --index / git add in the main checkout fits).
- Fix queued: fence git mutators (`apply`, `add`, `checkout`, `restore`, `stash`, `rm`, `mv`, `commit`, `merge`, `am`,
  `cherry-pick`) whose directory (cwd or -C) is the main checkout or another slot, and Bash redirects/`cp`/`mv`/`tee`/`sed -i`
  to an absolute path there. The guard goes in tools.py, not slots.py.

Process slip: this journal was first committed by mistake on the main checkout (2b379a261, journal-only, not pushed by me); this copy is the branch's.
