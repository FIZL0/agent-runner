# T337: full Settings page at 390 px, with Provider order

Ran the check F891 skipped: the whole Settings page, live, at 390 px.

- The live run page (main checkout's server) still serves code from before F891 (no `setorder` in its page), so it
  cannot show the row.
- F891's "Could not reach the run page" came from a bare `W.serve` with no config: the snapshot fails
  (`S.C` is None: AttributeError on `.notes`). `serve.py` here sets `S.C = Config(worktree)` first, then serves
  this worktree's code: `python3 serve.py <worktree>` prints the port; token `tok337`.
- `run shot http://127.0.0.1:PORT/?t=tok337#settings --width 390 --height 9000 --wait .setorder`: the page
  renders, page 390 px wide in a 390 px window (no sideways overflow). The only "past the edge" items are the group
  chips, a sideways scroll strip (the same on the live page, by design).
- order-390.png: the Provider order list cropped from that shot: six providers numbered, the two with no login
  greyed with Log in, up/down buttons, first's up and last's down disabled. Fits, no overlap.

No code changed.

**Not verified**
- Dark theme at 390 px: not shot (the check asked for the 390 px page only).
