# T269: make tests/test_control_harness.py robust

The race: the test sent a lone Escape, slept a fixed 0.3 s, then pasted the next message. The harness holds a lone
Escape 50 ms (it may start a paste mark). Under load node read the Escape and the paste in one chunk
(`\x1b\x1b[200~…`), and the Escape was dropped as "nothing here", so the interrupt never happened.

Fixed both sides:
- `harness.mjs` `Tells.feed`: a held lone Escape followed by another Escape is a key press (interrupt).
- the test's `escape(p, sid)` waits for the session's `[Request interrupted` entry instead of sleeping.

Checked: suite passes alone, and under 64 busy loops on 32 cores.

**Not verified**: the Windows branch (test_stopped_tool) — no Windows here.
