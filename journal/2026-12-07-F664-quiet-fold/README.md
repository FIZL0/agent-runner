# F664 Quiet heading folds

- `quietOpen/quietFlip/quietHTML` in 040-chats.js (placed before F471 so the chats_sent drivers' slice picks them up);
  sidebar (`qline`) and chats view (`sec`) both use it. Folded by default, kept in localStorage `quietOpen`;
  folded heading reads `Quiet (N)`; chevron rotates via `aria-expanded`. Click: `[data-quietfold]` in 183-click.js.
- The heading keeps class `qline`, so the drag drop (185-mic.js, position below `.qline`) still puts a chat in Quiet.
- CSS in 100-shared.css (button reset + chevron), outside the listed files: needed for the heading to look the same.
- Tests: new `test_quiet_fold_f664`; chats_sent drivers set `quietOpen` so their Quiet rows are drawn.

**Not verified**: no screenshot of the live page with quiet chats (needs a run with quiet chats; not set up here);
a real pointer drag onto the folded heading was not run in a browser, only reasoned from 185-mic.js.

Next: none.
