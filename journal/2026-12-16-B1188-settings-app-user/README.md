# B1188: `agent-runner settings` lists [app_user]

Reproduce on main: `python3 -c "from agent_runner.config import settings_reference as s; print('[app_user]' in s())"` printed False, and the new tests/test_config_settings.py failed on main (no [app_user] block, no key lines).
Fix: `config_settings.app_user_reference()` lists the block's keys, commented out, with defaults taken from app_user.py (EVERY, TOKENS); `settings_reference` appends it. After: the test passes; test_settings and test_cap_hold still pass.
Decision: the keys are commented out, since an empty start/shot/stop is no pass, and the Settings view (settings_snapshot) is left as it is: the task names the command.

**Not verified**: none.
