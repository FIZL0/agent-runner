# F693 Runner Home: trusted networks field

- `agent_runner/home_page.py` (new): GET/POST `/trusted` on Home; saving checks every entry with `trust.network_problem`
  first (nothing saved if one is bad), then applies the difference through `home.trust_change`, the code of
  `home trust add|remove`. Key only: refused from a trusted network alone or a signed-in device.
- `agent_runner/page/062-home-trust.js` (new): a "Trusted networks" section on Home's Devices tab, after Sign-in
  devices: the list with Edit; editing is a textarea, one per line, Save / Cancel. Hooked in from `050-home.js`.
- Tests in `tests/test_home.py`: validation, registry, HTTP key check.

Decision: placed under Devices (where Sign-in devices, the other access setting, lives), not on All projects.

**Not verified**
- The section's look at 390px and dark theme: not screenshotted; it needs a Runner Home serving with a key and the
  Devices tab clicked, which `run shot` (one URL, no clicks) cannot reach. It reuses card/fld/btn classes only.
