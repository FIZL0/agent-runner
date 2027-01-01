# F891 Provider order in Settings

Did:
- `[models] order` (provider names) and `[models] move_on` (bool) in config.py DEFAULTS/MODEL_SETTINGS, read and
  checked by `agent_runner/provider_order.py`. With move_on on and no `[models] fallback`, the order fills the
  fallback chain: each logged-in provider on the `code` role's tier (opus/sonnet/haiku through TIERS); a provider
  with no login (or one settle refuses) is skipped. An explicit fallback wins. fallback.py's existing logic does the
  moving at a limit and the going back after the reset.
- Settings: words in setting_words.py (in the models group); the switch is the generic switch row; the order row
  draws `page/062-provider_order.js`'s list (↑/↓, greyed + Log in for no login), each move a draft change.
- tests/test_provider_order.py: saved/settled, refusals, chain, skip no login, fake limit → next and back, and a node
  render of the row.

Decisions: the tier is the `code` role's model (the fallback chain is one flat list, not per task); the login check
is cached 5 min (antigravity's runs a program).

Tried: a live `run shot` of a test server's Settings at 390 px showed "Could not reach the run page" — the same on
main's code with an empty snapshot, so it is the harness, not this change. Instead shot the node-rendered row with
the page's CSS at 390 px: settings-390.png, no overflow.

**Not verified**
- Setup (`agent-runner setup`) does not ask for the order: not added, the Settings page is where it is set.
- The full Settings page live at 390 px (harness above); the row alone was shot.

Review fixes: the switch off with an order set now empties the chain (tasks wait, even with a fallback);
the tier is read through config.TIERS; the limit test runs on the chain the order made; unused rows() removed.
Logins are checked when the config loads (cached 5 min): a login added later applies on the next reload.
