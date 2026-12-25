# B1219 Chat view on the phone: blank band when scrolled up, solid panels, placeholder

## Reproduced on main (before the fix)

New test `tests/test_web_chat_see_through.py` (lab run page, long example chat c2, headless Chromium 390x844, touch),
copied into a detached worktree of main (/tmp/b1219main) and run there: 8 FAILED, among them

- `the lines go down to the slim box: no blank band where the box was` FAILED: frame content bottom 552px, slim box top 796px
  (the screenshot shows the text stop at "037-part.js" with ~200px of empty feed below, as the person saw in c281)
- `and up to the top of the screen` FAILED (top 50: the top bar's room blank too)
- `the dock / the message box / a chip or key / the Tasks panel is not solid` FAILED: alpha 1, no backdrop blur
- `typed words hide the placeholder` passed on main (see Not verified).

## Cause

(1) A whole screen (the harness loop's terminal, no prompt read) had a frame exactly the room between the top bar and
the dock. When the bars go away (slim), the dock's room and the top bar's room are left blank; the terminal had no
rows there.

## Fix

- 090-chats.js: a whole screen in the normal buffer is as tall as the room over the slim row (+2 rows; its top rows
  lie under the top bar). Going slim, `wholeSink` / `wholeSinkMore` move the frame down by as many lines as fit before
  the slim box and scroll its terminal down by the same lines (also as the reader scrolls further up), so nothing moves
  on screen; back, both go up again. Checked: the same buffer line stands at the same y (372px) before and after.
- 140-chats.css: over a session the dock is transparent, and the box, chips, keys, Tasks and question cards are the
  surface colour at 72% with a 12px backdrop blur; the slim ground under the box is transparent too.
- Rule in docs/style/session.md.

After: the same test passes in this worktree, every check (screenshots looked at: older/back/typed/slimtyped at 390px).

## Not verified

- (3) the placeholder drawing over typed text: does not happen in headless Chromium, neither typing in the box nor after
  a tap on the slim box (its fading copy of the placeholder is gone 1.5s later; test checks it). Likely WebKit (iPhone
  Safari) only; no iPhone with the run page here to try. Left for a check on the phone.
- Light theme of the chat: the lab chat uses the terminal's dark colours; light not looked at.

## After the spec review

- Back at the session's end (or a jump to it) the frame glides up instead of scrolling the terminal back; the sink keeps
  the terminal at least one line off its end, so going slim never puts it at its end (that unslimmed it at once:
  test_web_chat_bars_scroll caught it). feedWhole scrolls a sunk terminal back.
- (3) placeholder: a defensive rule hides the slim box's copy of the placeholder at once when the box is focused or has
  words (it fades over the box's first line otherwise). Not seen failing here, so not proven: left for the phone.
- The model pill is a `.schips .chip`, covered by the rule; the Tasks panel check uses an injected `.card.tcard` (the
  lab chat has no tasks), the same classes the real one has.
- A prompt-read chat (not whole) already had its frame reach the slim row (FOOT_ROWS, history overlay inset 0); only
  the whole screen had the band. If c281 still shows it, it is another path.
