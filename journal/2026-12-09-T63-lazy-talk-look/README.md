# T63 lazy look of an open chat at 1280px, checked by eye

- I built the talk_split test page with `:root.lazy` turned on and chat c2 open, then took a screenshot with `run shot --width 1280`.
- Result: the 300px sidebar holds the nav and the chat list, with Chat number 2 highlighted. The chat fills the rest of the width and has its header and composer. Since F705 there is no second list column, so the 280px talksplit rule no longer applies. There is no sideways overflow. Nothing looks wrong.
- No code change.

**Not verified**: none
