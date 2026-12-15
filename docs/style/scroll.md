# Style: Scroll

Part of [the style rules](../STYLE.md).

## Scroll

- **The page never moves on its own.** A refresh keeps the reading position in every view (`keepScroll()`): the first
  `data-k` on screen stays where it was. At the very top, new things show.
- **Talk is pinned to its newest words** when you open it, when you send (it glides there if you had scrolled up; see Scroll jumps), and while a reply comes in, unless you scrolled up. It has no jump button. The page scrolls a session only through its history, a scroller laid over the frame (see History in The session); otherwise the frame keeps its own scroll, and a refresh never redraws it. Scrolling up in a session scrolls it, and its bars fade away over the text; the slim message box stays (see The session).
- **Scrolled up, the chat stays put** (B937). Once the person scrolls up in a chat or session, nothing moves it by
  itself: not new output, a redraw, an answer to a question card, a card or the dock resizing. Only their own scroll
  back to the end, the jump-to-end pill, or their own typed message brings it to the end again.
- **A chat's history shows its scrollbar**: thin, `--line2` thumb on no track, `--faint` on hover; every other scroller hides its bar (F474).
- Going to a view starts at its top; coming back to one you left returns to where you were.
- **A new version loads by itself, only when nothing is lost or cut off** (`selfReload()`, F207): no finger down, scroll, animation, sheet, popup, selection, voice, focused box or message being sent, and nothing `refreshHold()` names. It comes back to the same view, chat and scroll place, with no toast, once per page print. Until then it shows the `.news` notice (`newsDraw()`) with one `.acc` button (Refresh) beside Later; Later stops it reloading by itself. Refresh keeps all typed words (`keepTyped()`) except secrets: a device form and a typed secret (`givesec:` keys) are not kept, so Refresh waits while one is open (`refreshHold()`). A new kind of field must be kept there or hold Refresh.
- **The off page turns into the app.** An off project's page (see Off page in GLOSSARY.md) becomes its run's app once the
  run is up, at the same address (`turnIntoApp()`), but not while a sheet is open on it.
- A reload opens what was open, drawn in the first frame, and never acts by itself: no mic, no sound, no focus on a box; typing mode is kept over a reload only when it takes under a minute. The one exception is Recorded's open mic where the permission is already `granted`, which starts no listen.
- **Talk's mic note** (`#micalert`, `micAlertDraw()`, F636): what keeps the mic from listening is a short `.small .v-bad` line above the mic row, never an overlay; each cause shows once, and a tap or `MIC_NOTE_MS` (5 s) takes it away. A mic not allowed keeps a quiet slash over the mic button (`.mic.denied`).
- **Talk opens on the mic.** Coming to Talk (from another view, chat or project, or the tab back after a minute away, `TYPE_STAYS`) ends typing mode and drops the box's focus (`talkBack()`); words stay the draft, and a redraw never does this. Where the mic cannot be used the box stays.
- A refresh also keeps focus, the caret (`keepFields()`), a text selection, what is folded open, and a code block's
  sideways scroll. In a Needs you sheet the field in use stays the same element (`sheetHTML()` patches around it), and so do the Settings search and a text field typed in on a Settings row (`settingsDraw()`), because a new one under the phone's keyboard loses its autocorrect; never put a typed value in markup: `keepFields()` puts it back.
- A notice (`.notice`) floats over the top of the view and never pushes it down, except in a chat: there it has its own
  row under the header, so it covers no text, and `noticeRoom()` keeps the text in place. Elsewhere it floats as
  before. In Talk the top bar may be away while scrolled up, and the notice's row moves up with it (See-through Talk).

- **The Claude login banner** (`.login`, `loginDraw()`) is a notice with no Later, kept until what it says is fixed, so it
  has its own row under the header in every view and covers nothing; a scrolled-up session (`.slim`) puts it away with
  the other bars. It has one button, Log in again, and goes by itself after a new login. Log in again
  opens a sheet (`SHEETS.login`) with numbered steps, `1. Open the sign-in page` and `2. The code the sign-in page
  gives you` with Send code, since a phone cannot press a link or paste in a terminal. The terminal (`claude auth login`
  in ttyd) sits under the steps in `.loginterm`, its frame put there by script, so a redraw never takes it. The other
  notices stand under it, in `.over`. A run's page shows the run's own words; Home, and All
  projects on any page, show Home's.
- **The run-off banner** (`.login` class, `#runoff`, `offDraw()`) says The run is not running (busy: Starting the run…)
  with one `.acc` button, Start the run, and no Later. It has its own row under the header, like the login banner, on
  every view but Home and Status, and on those two only while a chat is open (Home's Start card and Status's Run card
  say it otherwise); not on All projects. It shows only from a fresh snapshot.

### See-through Talk

- **The chat fills the view.** In Talk (`.see` on `.main`, at every width) the chat runs behind the top bar (`.top`),
  the round buttons and the message box (`.dockwrap`). The bar and notices are frosted glass on `--bg`; the side
  buttons, status line and box are frosted on `--surface`; the mic is solid with a `--shadow`. Nothing is drawn behind
  the buttons, so a touch between them reaches the chat.
- **Clear at rest.** `seeRoom()` measures the top bar, a notice's row and the dock, and pads the chat by that much, so
  the newest words sit clear of them.
- **The bar goes away.** Scrolling up 8px slides only the top bar off (`.away`, `barAway()`), and a notice's row moves
  up with it. It comes back on scrolling down 8px, at the end, or when a key puts focus in it. A refresh, new words,
  the keyboard and iOS's bounce never move it.
- **Also on a whole screen.** A session whose prompt the page does not read (its whole screen shows: the agent writes,
  runs a command, or draws a prompt the page does not know) puts the bars and box away the same way while its
  terminal stands off its end (`wholeBack()`), and brings them back on scrolling down. The frame keeps its size: the
  room they leave is the terminal's colour, never a resize of the session (B1130).
- **Fixed parts stay.** The speaker, the mic (full size), the keyboard button and the status line never change on
  scroll.
- **Reduced transparency.** Under `prefers-reduced-transparency`, where the browser reports it, the bars, buttons and
  box go solid. A chat with the real session has a solid header and message box at rest: the frame runs under them. Scrolled up, the dock has no ground (see The session), so the text shows around the chips and the box.

