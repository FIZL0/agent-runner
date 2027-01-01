# F929 merge-parents rule
kept_work no longer keeps a gate tree whose detached HEAD is a merge commit whose parents are each on a branch/remote
or are themselves such merges (queued merges stack: sa-local-runner gate3's parent was another queued merge, so the
flat R227 rule alone did not free it). Depth capped at 20. Tests added.
Dry run of old_gates on rycs (this machine): lists openmx-mods gate2 and sa-local-runner gate3; no tree shows
"unpushed" any more. Nothing was removed (dry run only).
**Not verified**: none
