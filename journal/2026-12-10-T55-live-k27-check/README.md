# T55: run B1056's skipped check (live opentennis K27 card framed)

Result: not possible on this machine.

- The check needs the live opentennis run's K27 concept question card. On this machine `~/repos/opentennis` is a
  checkout last committed 2026-10-23: its plan (`plan/TODO.md`, `plan/DONE.md`) has no K27, `git log -S K27 -- plan`
  finds nothing, and its notes (`context/notes`) hold no `concepts/` folder. No other opentennis checkout or run is here
  (`~/runs` has none).
- F719 (concept pages kept as local copies via `plan concept --file`) has landed, with its own test that the card
  frames the kept copy; that covers the mechanism, not the live K27 card.

**Not verified**: the live K27 card on the person's opentennis run page: that run is not on this machine. A person
opens the opentennis run page, Needs you, the K27 question card, and checks it shows the page framed, not only a link.
