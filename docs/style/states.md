# Style: States

Part of [the style rules](../STYLE.md).

## States

Every list and view has all four, drawn the same way:

- **Empty:** one calm sentence with its full stop (`emptyCard()`), and the way to add one when there is a way. Never a blank.
  Needs you has the same line in every view that lists it, `Nothing needs you.`, with no icon and no second line.
- **Loading:** `Loading…` in `.small`, only where nothing is there yet. Old content stays while new loads.
- **Working:** `.livedot` beside the words; a button that is sending is `.busy` and stays where it is.
- **Opening:** a press that leaves for another project's page marks it at once (`openProject()`, `.opening`): Opening… with
  a `.livedot` in the words of its row and card, its Open button `.busy`, the project's name in the sidebar (`.slevel`)
  when that is the project's level, and a toast when none of these is on screen. The mark goes when the page comes back,
  its load fails, or after `OPEN_MS`.
- **Starting:** a chat this page started reads `Starting the chat…` until its first reply or 2 minutes (`bornNow()`),
  never Loading or ended while its session comes up (F196).
- **Failed:** what did not happen and why, in `--bad`, with Retry or the way out. Nothing the person wrote is lost.

- **Repeated failures:** a thing that failed several times lists one short line per attempt (its cause, what the
  repair did) under a count of the causes (`4 conflicts, 2 test failures`); full paths sit behind a Details fold, never cut
  mid-word in the line (F806). Items folded into a card read as body text under their own heading, 2 lines with Show more.
