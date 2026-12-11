# T76 T60's skipped check: the Tasks row in a real harness chat

Found real harness chats on the running run app by asking /live of c236..c243; c239 ("GitHub issue replies",
harness, about B1104, which is still open) has a task card. `run shot` of the live page `#c239`:

- `390-dark.png`, `390-dark-later.png`: the Tasks card (count 1, − and ✕) spans the full width above the
  session chip row (Working, model) and the composer. No sideways overflow.
- `1280.png`: same, as wide as the composer column. No overflow.

The check passes: in a live chat the Tasks row takes a full-width row above the composer.

Tried: `--wait .tcard --click [data-tmin]` to shoot the minimized chip; the shot reported `.tcard did not show in 20 s`
on that try (the same wait worked a minute before without the click). Not chased: the minimized chip was shot in T60's fixture.

**Not verified**: the minimized Tasks chip in the live chat (the click run above did not take a shot).
