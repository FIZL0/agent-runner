# F881b: Antigravity always offered, with an Install step

- `login.py`: `agy_path`, `agy_install` (the official installer, `curl -fsSL https://antigravity.google/cli/install.sh | bash`, checked live: it installs agy to ~/.local/bin), `agy_login` (install when missing, then `agy login`). `run login antigravity` now does that, and `--reopen` works for it.
- `setup_models.py`: setup lists Antigravity (LISTED = built-in + CLI providers) whether agy is there or not ("not installed: picking it installs it, then logs in"); picking it installs and logs in.
- `provider_login.py`: Settings' Log in button for Antigravity runs `run login antigravity` when agy is missing, so it installs first. The Settings Providers list already showed Antigravity always (agents_here lists CLI_PROVIDERS).
- `tests/test_setup_models.py`: picks now count 6; agy mocked away (this machine has /usr/bin/agy, which the recorded subprocess calls picked up).
- Shot: live run page Settings at 390 (page code not changed by this task); chip row scrolls sideways as before.

**Not verified**: a real install run (it would change this machine, which already has agy); the Settings row's command text still says `agy login` when agy is missing (left as is: an existing test pins it; the Log in button does install).
