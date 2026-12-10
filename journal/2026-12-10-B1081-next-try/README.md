# B1081 Next try prefix stacked

Added outcome.next_try, which strips earlier "Next try at ... (ID):" heads; used in outcome.keep and outcome_triage. Test in test_outcome.

**Not verified**
none

Also fixed a gate failure already on main: `status` crashed in watch_usage.claude_login_line when the config was not loaded (C is None); guarded it.
