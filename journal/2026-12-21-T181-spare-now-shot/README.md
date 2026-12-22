# T181: Settings screenshot of the three-way Use spare limit choice

Ran F823c's shot script again (copied here as shots.py, with more retries because the first settings read in headless chromium is sometimes dropped).
It serves this worktree's run page on a throwaway repo and takes Settings at 390 and 1280 px.

- upkeep-390.png and upkeep-1280.png: the "Use spare limit" row now shows a dropdown (it was a switch before F829a), set to Off. No sideways page overflow.
- The dropdown's three options are Off / Near the weekly reset / Now (setting_words `_CHOICES['run.spare_limit']`, config_settings `(False, True, 'now')`).

Tried and failed: the 2-try loop from F823c failed one run (no [data-setload] or [data-setopen] found yet); 5 tries worked.

Seen but not part of this task: the sticky section chip bar sits over the "Audit by itself" row in both shots, and the chips go past the edge at 390 (that row scrolls sideways). Both were already there.

**Not verified**: the opened dropdown list. Headless chromium draws a native select closed, so the three options are checked from the code, not a picture.
