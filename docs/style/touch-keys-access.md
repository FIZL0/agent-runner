# Style: Touch, keys and access

Part of [the style rules](../STYLE.md).

## Touch, keys and access

- A finger's target is at least `--tap`. Hover only adds: whatever it reveals, touch shows or puts in a row's sheet. A chat row's
  three dots open its buttons in the row itself (`.rowacts`): Rename, Pin, and Delete where the dots were, so two taps on
  that spot delete, with Undo. One row is open at a time, and a tap elsewhere only closes it. The rename row (`.renform`)
  has a Cancel button (✕, at least `--tap` on touch) beside its field: Cancel, Esc or opening another chat (`renameLeave()`)
  keeps the old name and sends nothing, and that same press opens the other chat; Enter saves. A
  small button that must be 44px with any pointer gets its target from an `::after` over it (Home's Talk chip), so it
  still looks like the ones beside it.
- Text boxes are 16px or more, so a phone does not zoom.
- **A hold selects words only.** On touch (`any-pointer:coarse`) nothing can be selected from `html` down: a hold where there are no
  words (the scrim) had iOS select the whole page. What people read and copy opts back in, in the one B814 rule at the end of
  `page/190-shared.css`: add a new reading surface to that list. Name the words' own element, never a whole
  list, card or view. A button is never selectable, also inside those words; a link keeps its own callout, also one drawn as a button.
- Every multi-line message box decides Enter with `boxEnter()` and puts `enterHint()` on its textarea, so a phone's Return makes a new line.
- Touch listeners that watch a gesture are passive, except a `touchmove` that must keep the page still: the drawer
  swipe, a pull to refresh and a row drag (a pinned chat's row, or a lifted Plan queue row), and the `touchend` that makes a tap's focus on a text box (`kbTapEnd()`, iOS only) and the lift's `touchend` (`liftEnd()`). Those call
  `preventDefault()` only once the gesture has started, so a scroll stays smooth; the `touchend` calls it only for such a tap, or once a row has lifted, so no click follows.
- A touch is one thing until the finger lifts. One that scrolled never becomes a swipe, and a drawer swipe never scrolls.
  Decide under 10px: iOS cannot cancel a scroll that has begun.
- **Pull to refresh.** On touch, a finger that starts in the main view or the sidebar with everything under it at its top
  and moves mostly down pulls a small spinner (`.pull`) after it, with resistance (`pullAt()`). Past 70px the spinner is
  ready, and letting go does what Refresh does (`newsRefresh()`); if Refresh is held, or the pull was short or
  cancelled, it springs back, at once under `calm()`. Not over a sheet, popup or concept, nor in a text box, an iframe or a row
  being dragged; a second finger ends it. The document stays locked, so the browser's own pull never fires.
  One spinner (`refreshSpin()`, B1013) for a pull let go and the Refresh/Reload buttons (`data-newsrefresh`, shown at
  the top of the main view): one coloured arc goes round from the angle the pull left, the reload starts once it is
  drawn so it spins until the page goes, and a held refresh springs it away. Reduced motion: a still ring.
- A swipe leaves text boxes, sideways scrollers, a row being dragged and mostly vertical moves alone. B1329: except one that starts in the left 32px (`SWIPE_EDGE`): that is always the drawer's, even on a chip row; and no view's main column scrolls sideways (`.col{overflow-x:clip}`), so a too-wide child never turns the whole view into a sideways scroller.
- **Work list swipe** (B1006, `workSwipe()`, `agent_runner/page/145-work.js`): on the Work page a sideways swipe (60px or more, at least twice as far sideways as up or down, under 800 ms, no scroll in it) on the sections under the chip bar moves to the next chip (left) or the previous one (right), as a tap on it would; the drawer's swipe does not start there. The Work page itself never pans sideways (`overflow-x:hidden`, `touch-action:pan-y pinch-zoom`). B1014: a swipe right still opens the drawer when it starts in the left 40px or the first section is shown (`workDrawerSwipe()`); the chips' swipe ignores a touch that starts in that edge.
- **Number keys** (F686, `navKey()`, `NAV_KEYS`, `agent_runner/page/152-tabbar.js`): with no modifier, out of a text box and with no sheet open, 1 to 7 open Needs you, Work, Goals, Talk, Tools, Settings and Concepts.
- Every control is a `button`, `a` or form field, reachable by Tab, with a visible `:focus-visible` ring. Esc closes the topmost thing only.
- Live words (the talk line, the toast) have `role="status"`.
- A link to the app's own pages never opens a new tab on the Home Screen: `appLink()` decides. A concept opens over the
  app (`.cview`, `conceptOpen()`) with Back; other sites keep `target=_blank`. The status bar is the default style,
  coloured by `theme-color`, never `black-translucent`.

### Keyboard

- iOS shrinks only the visual viewport, not `dvh`. While a keyboard is open, `kbFit()` gives `.app` the visual
  viewport's height and offset and the class `.kb`; on close both go back to the stylesheet's.
- While open: no bottom safe-area inset on `.app`, less bottom padding on `.dock` and the sheet, and the header stays
  on screen. Talk stays at its newest words while pinned; one scrolled up stays put.
  In Talk the top bar may be away while scrolled up; the keyboard never brings it back (See-through Talk).
- The session keeps its size: opening or closing the keyboard never resizes it (see The session). The frame moves with the box instead. `feedRoom()` takes the bottom inset off too, as `.app` has none while the keyboard is open.
- The document never scrolls (`html` and `body` are locked). Only `.body`, `.side`, `.sheet`, small lists and a session's history (`#feedpast`) scroll.
  Anything with a text box lives inside `.app` and is sized in % or `cqh`, not vh, while the keyboard is open.
- Never `scrollIntoView` to show a field being typed in: `kbReveal()` scrolls its own scroller. Pinch zoom is left
  alone. Safari's own address pill and arrows bar cannot be removed in a tab.
- Outside `.app` (behind Safari's bar, around the keyboard) shows `html` and `body`'s `--page`, the view's own colour
  (the grey band in B160's recording was the app's `--bg` behind a black chat; Talk's and a chat's is the terminal look's ground); `theme-color` follows it (`pageColor()`). Safari tints its bars from a fixed layer over the page's edge, so
  a change of view puts new `.edge` strips there (under the drawer and the sheet).
- A tap's focus on a text box in iOS is made by `kbFocus()`: `preventScroll`, and the box see-through for two frames, so
  Safari does not pan; the caret goes to the end (a second tap places it). A box a script
  focused without a keyboard is blurred first. Every scripted `focus()` of a box passes `preventScroll:true`, with `kbReveal()` where it must come into view.
- On touch, opening a chat never focuses its box, nor does the chat a first message starts; focus left in a text field is dropped (`open()`), so the keyboard goes and the box sits at the foot. Only a tap on the box, + Task or a card's Chat brings it. A starting chat that gets its name keeps its focus. A desktop pointer focuses the box on open.
- On touch, a swipe that ends with the sidebar drawer newly open, or the menu button opening it, drops the focus of a text field (`drawerBlur()`), so the keyboard goes; the draft stays. A cancelled swipe, or one that springs back closed, keeps it, as does a drawer already open and the rename box (`startRename()` opens the drawer and focuses its field).
- `.app` keeps full height until the visual viewport changes, and gets it back at once on blur. It must not stay shrunk
  with no keyboard: while the keyboard is open, `kbFit()` also runs every `KB_ASK` ms (any browser), as a resize event
  can be missing. On iOS, a focus no press caused, with no keyboard and more than `KB_MS` after the last field was left,
  over a viewport still short, is not a keyboard (`kbEnter()`, `kbGone`) until the viewport's height changes, a press
  focuses a box, or the person types. Also on iOS, going to another app with the keyboard open blurs the box; what was
  typed stays. A viewport that stays short while the box keeps focus in this app, or is focused again within `KB_MS`,
  cannot be told from a keyboard.
- For 900ms (`KB_MS`) after a field is entered or left, `kbFit()` runs each frame on iOS, as events come late and in any
  order, and follows Safari's pan so the header stays on screen.
- The viewport meta has `interactive-widget=resizes-content` for browsers that have it.
- The session and the message box never both hold focus (see The session).

### Lazyrunner

- Lazyrunner (UI settings: Layout) is only a CSS layout (`189-lazy.css`) and a key layer (`189-lazy.js`) over the
  page's own sidebar and views: it draws no view, panel or renderer of its own and hides no sidebar row, so both
  layouts have the same panels (`tests/test_lazy.py`). Its keys press the buttons the page already has.
- It applies from 760px of width; a phone stays Standard. Its keys act only in normal mode: never while a text field,
  a select or a sheet has the keyboard (Esc leaves insert mode as it always did).
- A theme picked in UI settings sets `data-ui` (colours from theme.py's table) and `data-theme` (light or dark) on the
  root; Standard leaves both off and follows the device. UI settings are kept per browser.
- The numbered panels run down the wide sidebar in order: [1] Home, [2] Work, [3] Needs you, [4] Review, [5] Concepts,
  [6] Goals, [7] Tools, [8] Settings, then [9] Chats at the bottom; [0] is All projects. The numbers always follow the
  row order: a row that moves takes the number of its new place. Each row also shows its letter (H W Y V X O T , and
  c for Chats); a focused or open row keeps it readable.
- `c` opens the Chats panel (like 9; again folds it). `n` starts a new chat everywhere but Plans, where it adds a
  task; `N` starts a new chat everywhere. The + Chat button shows [N].
- Its run keys (`+ - P G S`) are the terminal UI's, read from the run controls list (`ui_model.RUN_CONTROLS` `tui`),
  and the keys sheet lists them from that list; a key whose button is not in view opens the panel that draws it
  (Home's Run card, Plans) and presses it there (`lazyPress`).
- The terminal theme is monospace with square corners.
- The key bar is one line, lazygit-style: only the keys of where the focus is now (list, chat, main pane, page,
  insert, All projects), 1-2 word labels ('j/k move', 'enter open'), paired keys written 'j/k', ending with
  '? all keys'. It never wraps: what does not fit is clipped. The ? sheet keeps the full list. Moving the highlight onto a chat row shows that chat in the main pane.
- Selecting the Tools or Settings panel only shows it; Enter goes into its page (PAGE mode): j/k/Tab move between its
  controls, h/l switch tabs, Enter/Space press, i/Enter type in a field, Esc stops typing and a second Esc goes back
  to the panel list. The key bar shows those keys there.

- **Tools terminal** (F679, `agent_runner/page/132-tools-terminal.js`): the terminal sheet fills the screen, tabs on top (+ opens one in the project, home or a task's worktree), a key bar at the foot whose Ctrl and Alt stay down for the next key only (`aria-pressed`). A touch on it that moves mostly sideways (decided under 10px) sends ← or → for every 12px; up or down stays a scroll. Its text is JetBrains Mono Nerd Font when the device has it.
