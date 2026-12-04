# F652 history: wrapped addresses and markdown links

- pastLinked takes the row before's text (when that row is full) and the row after's text: an address at the end of a
  full row is linked with the next row's leading part added; the next row's leading part links the whole address.
- [label](address) is one link over the whole markdown text.
- 092-history.js: rows render via pastLinkRow(i); their key includes neighbour texts so a changed neighbour redraws.
- First try clashed with pastEsc already in 021-history.logic.js; reused it.

Only two rows: an address over three rows links the middle row only as part of the first.

**Not verified**: in a real browser (only node unit tests of pastLinked); the wiring in 092 is read, not run.

Review fixes: real continuation rows start with a two-space indent, so the join reads past it (checked end to end in
node: pastLines at 40 cols, then pastLinked per row, both rows link the whole address). Known risk: a full row ending in
an address followed by an unrelated word on the next row joins them; rows carry no soft-wrap mark to tell.
Next: mark soft-wrapped rows in pastLines so the join is exact.
