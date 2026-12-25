# T205: the B1222 check, a blocked (spare) task's Needs you card in a browser

## Did
- `run demo /tmp/t205demo`; added `R9 (spare) …` to its plan, wrote docs/spare/R9.md (headings, a list, an
  ordered list, inline code, bold) and an ask file with only a one-line "summary".
- Ran the real path: `spare_prompt.card_text` (as `done --blocked` does; it returned True and copied the
  markdown to "text"), then `plan.block` with a DECIDE line `[Merge (recommended) / Keep both]`.
- Served the demo with this worktree's `web.serve` and took headless shots at 390 px (`run shot`).

## Seen
- t205c.png: R9 is a plain Choose card (not a concept card, no white embed), its options as buttons.
- t205d.png (card opened): headings, bullets, numbered options, code and bold all render; no sideways overflow.
- Snapshot: need R9 has `concept: ""` and `detail.text` holding the markdown.

## Tried that failed
- Shot through Runner Home's /p/t205demo/ with no run up: page says "Could not reach Runner Home"; I served
  the project directly instead.

## Not verified
- A (spare) task blocked by a real agent session in a live project: none was blocked on this machine; the demo
  takes the same code path (card_text, plan.block, snapshot, page).
