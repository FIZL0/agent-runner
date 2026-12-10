# B1081 Next try prefix stacked

Added outcome.next_try, which strips earlier "Next try at ... (ID):" heads; used in outcome.keep and outcome_triage. Test in test_outcome.

**Not verified**
none

Also fixed a gate failure already on main: `status` crashed in watch_usage.claude_login_line when the config was not loaded (C is None); guarded it.
Root cause: watch_usage binds C from state at import (None in a later-loaded process) and test_watch patched watch.C only since the C93 split. claude_login_line now falls back to state.C; test_watch patches watch_usage.C too.
