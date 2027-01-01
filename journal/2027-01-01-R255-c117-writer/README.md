# R255: what staged C117's draft in the main checkout

Result: writer not identified; nothing to stop in gitops.py.

Checked: .runner/C117-stale-staged.patch is `git diff --cached` (index = C117's split config.py + new
config_hook.py, HEAD = old). run.log 17:42-17:52 shows no runner step staging it. Read every git write that runs in
the main checkout: gitops.push (merge/reset --keep restores index), land.move_edits_aside (scratch index),
join renumber and done_premerge (scratch GIT_INDEX_FILE), branch_queue.move_out (update-ref only when not checked
out). None leaves the index ahead of HEAD. The reflog holds no entry for the window.
The same happened to F890h and F891 the same evening (merge-health.md R235/R236), so the writer is shared by
tasks: most likely a session using main-checkout absolute paths plus `git add`, not a runner step.
Already handled: B1370 (stale_main.py saves and clears a draft), B1371 (dirty checkout not sent to repair).
R238 is the same question with the slots.py guard as its fix; it stays the place for that work. No new task filed.

**Not verified**: the actual writer (no session transcript or reflog of that time survives).

Mishap (and a lead): I first committed this note in the main checkout by mistake (cwd was the main checkout, not the worktree), as R237 also did. Undone there (mixed reset of my own unpushed tip commit), cherry-picked here. A session that starts in the main checkout and runs git add/commit there is the likeliest writer of the staged drafts.
