# Style: Motion

Part of [the style rules](../STYLE.md).

## Motion

Motion shows where a thing came from, where it went, or that it changed. Nothing else moves.

| Token | Value | For |
|---|---|---|
| `--dur-fast` | 150ms | a press, a chevron, a fade out, the jump button's fade (`.pastjump`) |
| `--dur` | 200ms | a card, row or message coming in, a cross-fade, a view's fade |
| `--dur-slow` | 250ms | what leaves collapsing, the scrim, the project list's slide (`.sghost`) |
| `--dur-bars` | 400ms | a session's bars going and coming back (`.slim`), the jump button's rise (`.pastjump`), and nothing else |
| `--dur-spring` | 450ms | the time of either spring |
| `--spring` | `linear()` curve, about 4% overshoot | cards, messages, pills, what glides, a press let go |
| `--spring-soft` | `linear()` curve, no overshoot | the drawer, the sheet and views, whose edge must not show a gap |
| `--ease` | `cubic-bezier(.2,.8,.2,1)` | fades and the rest: ease-out |
| `--pulse` | 1.6s | the one loop: work going on now, or the mic listening |

- **Springs.** Both are CSS `linear()` curves, with a `cubic-bezier` fallback for browsers without `linear()` (`@supports`).
- **Only `transform` (and `translate`), `opacity` and `clip-path`**, with `visibility` to take a closed thing out of reach, and a switch's
  `background-color`. Never height, width, top or margin; the scroll position is the one exception (see Scroll jumps). A transition's duration is a token, or a `calc()` share of one; the one raw duration allowed is `0s`, delayed by a token, to swap a stand-in in or out at the end of a motion. Every `el.animate()` goes through `moAnim()`, which reads the
  tokens and returns nothing when `calm()`; `kbGlide()` and the velocity spring `springRun()` check `calm()` themselves, and `feedGlide()` places the frame at once under it.
  `calm()` is reduced motion or a hidden page.
- **Views.** A chat opened from another view slides in from the right over the one that was there, and back slides it out,
  wherever it was pressed (a row, a card, Back, Esc). `viewGo()` runs this as a View Transition where the browser has
  them. Chat to chat there is no slide and no View Transition: the title, the box, the draft and the screen change at once,
  and the sidebar row's title does not fly to the top bar.
  Without View Transitions, with the keyboard open, or where focus must move in the tap (`about()`, new chat),
  `viewSlide()` slides the new view in. A press during a View Transition ends it and lands on what is there, and
  refreshes wait while it runs, as for a press. The real session's frame slides whole; nothing animates inside the
  terminal. Another view (Home, Plan...) fades in and rises 10px. A concept's page in the Home Screen app
  slides in from the right and back out, out of reach at once (`conceptOpen()`, `conceptClose()`); a new Talk chat's
  view fades in and rises. The outbox popup fades out too (`popOut()`).
- **Sending.** Your message springs out of the message box to its place in Talk and in a starting chat (`sentFrom()`).
  To a real session, a copy of the bubble leaves the box upward and fades (`sendFly()`); the session itself draws it.
- **Talk.** A new reply's blocks fade in one after another. When a reply grows, only the added words fade
  (`freshWords()`). While at work a wave of three dots (`.wave`) stands beside the words. The `--pulse` loops stay in
  step over redraws (`loopsInStep()`).
- **Lists.** `glideSpot()` notes where each keyed thing and section heading is on screen before a redraw, and `glide()`
  moves it from there to its new place after (FLIP, `--spring`). A card or row that left collapses; its copy has no
  `data-`, ids or typed words, takes no pointer events and is `aria-hidden`, so it reads as gone at once. A new one fades
  in and rises 14px (`enter()`, which remembers when a key was born, so a redraw mid-way continues it). No glide when the
  view changed, while typing in a field of that list (unless a fold's press asked, see Folds), or for more than 8 leaving at once (the whole list changed).
- **Counts and states.** A count rolls (`roll()`, class `.roll`): up when it grew, down when it fell. An element
  with `data-roll` and its words in `data-v` does this; any other state word that changed fades in. The state pill rolls and morphs from its old width. The message box grows and shrinks by a glide (`grow()`).
- **Press.** Buttons, chips and rows scale down a little while pressed, and spring back when let go (`--spring`).
- **Scroll jumps.** A scroll that a press causes glides (`scrollGlide()`, on `--dur-spring` and `--spring-soft`): `toEnd(true)`
  when Talk sends or its mic or typing changes while scrolled up, `kbReveal(el,true)` when a refused Done in Needs you
  moves to its field and Rename to its row, and the slash menu's arrow keys, and a session's jump button (`pastDown()`). A redraw midway continues it. A pointer,
  touch or wheel on the box stops it (`scrollStop()`); another view or sheet ends it. Everything else jumps at once:
  first load, a refresh (`keepScroll()`), Talk following a reply (a glide under way is left to reach the end), `kbReveal()`
  while typing, a view's or sheet's own place, a new Talk chat, a notice's row (`noticeRoom()`), and all of it under `calm()`.
- **Folds.** A fold (a button with `aria-expanded`) wraps what it shows in `foldIn(key, html)`, a `.foldin` box with its
  `data-k`. A press on one, or on any button of the sheet, sets `MO.folded`; for the next `--dur-spring` all the motion it
  causes is on `--spring-soft` (`folding()`, `FOLD_MO`), also over a redraw, so words that load in that time go on too,
  and later ones for the fold that is open. `enter()` reveals the box with a clip from its button, `glide()` moves what
  stands after it, `foldEdge()` moves the card's lower edge (`clip-path`; room is kept by padding until it ends), and
  `leave()` closes a copy of it that goes with its button. `sheetMoves()` does the same in the sheet with its edges
  (`shotEdges()`). It works with a field in use too, since a press asked for it. Without a press (a refresh) the Lists
  rule holds. A chat row's buttons (three dots, touch) slide in and out (`rowExpand`, `rowActsOut`), and the session's
  key row slides in and out while the frame follows (`keysToggle`). Instant under `calm()`.
- **Drawer and sheet.** They open and close on `--spring-soft`. A sheet that takes another's place moves its edges from
  there and its words fade in (`sheetOver()`); its scroll is at the top at once. Released by a finger, they go on from where they are
  with the finger's speed (`springRun()`, frames from `springFrames()`). A finger can catch one mid-way, and a flick
  closes a sheet even when it is short.
- **Pictures.** A picture in the Needs you sheet opens out of its thumbnail and goes back into it (`shotGo()`:
  `transform` and `clip-path` on `--spring-soft` and `--dur-spring`; a copy, `.shotfly`, goes back over the sheet), and
  the sheet's edges, title and foot move with it. The words beside it fade in. Back returns to the scroll place left.
  Under `calm()` both are instant.
- **Kept.** The scrim fades. The Talk dock's mic and box cross-fade. Talk's top bar slides off when you scroll up
  (`.away`, transform only). A session's bars go over its text as the reader scrolls up
  (`.slim`) in one motion on `--dur-bars` and `--ease`, all CSS transitions, so a reversal goes on from where it is: the top bar and a notice's row slide off the top edge and fade, the chips fade, and the message box shrinks into the slim message box (`.slimbox`) and grows back, its bottom edge still (`.slimskin`, `.slimground`, `.slimfoot`, `.dockclip`; `.slimground` is the one ground left while scrolled up, see The session); the dock's words ride down onto the slim row's place. Its inner fade (the slim box's buttons) and delay are shares of `--dur-bars` by `calc()` (.6 and .4), so top and bottom stay in step when the token changes. No line moves when they go or come back (`feedShare()` takes
  part of an upward scroll only while they are away). A chevron turns. The message box, Talk's words and the sheet glide
  (transform only) to their place when the keyboard opens or closes (`kbGlide()`). The session's frame glides in step with the message box (`feedGlide()`), on `--dur-slow` and `--ease`, from where it is on screen now; under `calm()` it is placed at once. It also glides when its rest changes (The session, At rest). A box growing or shrinking by lines glides too (`growGlide()`, the frame with it by `feedGrow()`; over a session the whole `.dock` glides, on the same duration and ease, not `--spring-soft`). The one exception to first load: the
  project list slides in from the left over the project's own sidebar and back out (`.sghost`, transform only,
  `--dur-slow`), and so does arriving at another project from the list (`sideShow()`).
- **Interruptible.** A new motion starts from where the thing is on screen now, and nothing waits for a motion to end.
  State and focus are final at once; only the drawing follows, and so does the scroll position a press moves (see Scroll jumps).
- **What never animates:** the thing the person is reading: a refresh keeps the first keyed thing on screen where it was
  (see Scroll; `keepScroll()` measures without transforms under way). Also anything inside the terminal, a scroll no
  press caused, anything on first load, and a redraw of the same thing.
- **Dock popups share one motion:** every popup card over a chat's box (the question card, the task card, any later
  one) is a `.card` with `popupBar()` and is drawn through `dockMove()` (`questionDraw()`, `dockDraw()`): a new or
  changed card (its `data-k`/`data-v`) fades and rises in, a card that only moved because one above it changed height
  glides from where it was, and the frame glides with them (`feedGlide()`). A new dock popup adds its class to
  `DOCK_CARDS`; never its own `el.animate` or a CSS height transition. An open task card is at most
  `min(60dvh, 100dvh - 220px)` tall (40% of the app with the keyboard up) and scrolls inside itself, as the question
  card does, so a long one
  never runs under the header or past the message box (B991, 020-chats.css).
- **New means new:** give a thing that can come and go `data-k="its key"` (and `data-v="its state"` if it has one).
  `enter()` animates only the keys that were not there before, and nothing before the first snapshot. Your own message
  has `data-t` too, so it comes in once, not again when it is sent and when it lands. Never animate from a class in
  the markup: the markup is drawn again on every refresh.
- **A finger leads.** While it drags, the drawer follows it with no transition; on release it goes on with the
  finger's speed (see Drawer and sheet).
- **Reduced motion:** under `prefers-reduced-motion:reduce` there is none. One rule at the end of the stylesheet
  zeroes every duration, so nothing needs its own. `calm()` is true then too, so every script motion returns at once,
  and no View Transition is started.
- **Words too wide slide, they are never just cut:** a DECIDE question or answer button whose words are wider than
  its box gets `.marq` (`marqSweep()`, 090-chats.js; `MARQ_SEL` names where): it pauses, slides to the end, pauses and
  slides back, on a loop, by the box's own scroll place (`marqStep()`, no keyframes). Hover pauses it; a tap stops it
  and lets the words wrap (`.marqstop`) until they change.
  Under reduced motion the words wrap. Words that fit never move.

