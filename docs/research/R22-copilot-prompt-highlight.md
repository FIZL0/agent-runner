# R22: blank highlighted rows after a one-line Copilot prompt

Status: partly checked. The screenshot (.runner/uploads/20261128-122712-image.png) is not in this worktree, and a raw
capture needs a signed-in Copilot turn, which an unattended run does not start. So the cause below is reasoned from the
code, not measured.

## What draws the rows
- Copilot CLI (Ink/React TUI) paints the prompt box with a background colour (SGR 48) and fills each row's width with
  spaces or erase-to-end-of-line (EL, `ESC[K`) in that colour. When the prompt is one line, it leaves the rows its
  multi-line height reserved (the input area's old height) and redraws them in the highlight colour: they are
  blank cells painted by the app, not by the page.
- B887a (session_frame.py `tabFill`) handled only tabs, which move the cursor without painting.
- xterm.js paints EL and ECH with the *current* background, so those rows show as highlight too: the page draws what
  the app sent. Likely cause: the app clears them with the highlight colour still set, or the chat's screen is
  taller than Copilot's idea of it (resize race, see B883) so Copilot paints rows it later considers gone.

## Can the chat's screen fix it?
Only partly. The page cannot tell an intended highlight row from a stale one by colour alone. Options:
1. Fix nothing: it is Copilot's own redraw, and a local terminal shows the same if its size matches.
2. Check the size sent to the tty matches the page's rows after resize (B883 path); a mismatch is the likely trigger
   and is fixable in session_frame.py.

## Next step (queued)
Capture raw output with `script`/ttyd's websocket for a one-line prompt and look for `ESC[48;...m` followed by
`ESC[K` or runs of spaces on rows after the prompt line; compare the tty size with xterm's rows.

## R23 capture (Copilot v1.0.117, `script`, 100x30 pty)
Ran interactive `copilot` under `script` (trust prompt answered, then `say hi`). Not confirmed:
- The one-line prompt (`❯ say hi`, then cursor-moves and `ESC[K`) uses no background colour: zero `ESC[48;…m` sequences. Only
  the trust menu used `ESC[97;44m` (highlight) and a `[Current]` tag; the prompt box is drawn with box-drawing lines, not a fill.
- Repaint is by cursor-up (`ESC[nA`), `ESC[K` and absolute `ESC[r;cH` moves, not runs of highlighted spaces.
- The turn itself was refused by an org policy ("managed setting"), so a reply redraw was not captured; no blank
  highlighted rows appeared in this pty at a matched size.
Conclusion: the "EL/spaces in highlight colour" cause is not seen here. Remaining likely cause is a size mismatch
(B883 path) or a terminal-side reverse/background state from the screenshot's theme. Capturing needs ttyd's websocket at the
page's size with a turn that is allowed; not possible unattended here. No code change queued.
