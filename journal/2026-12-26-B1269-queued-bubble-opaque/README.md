# B1269 queued bubble opaque
Cause (obvious): `.u.pending{opacity:.7}` (060-shared.css) fades the whole queued bubble, background too, and the bubble floats (absolute) over the feed in `.feedqueued`, so feed text shows through. Fix: `.feedqueued .u.pending{opacity:1;background:var(--bubble);color:var(--muted)}` in 090-chats.css; the words stay muted so it still reads as queued.
**Not verified**: no screenshot of a busy session with a queued message (needs a live working session); the rule is plain CSS specificity over `.u.pending`.
