# T260: live check of B1256 (forced run at 95% weekly usage)

- Ran tests/test_background_caps.py: all ok (forced start, force --off keeps caps, restart).
- T243 already checked the status line with a simulated 95% forced state.
- Live `run status` now: usage caps off, weekly resets in 156 h; weekly usage is nowhere near 95%.

**Not verified**: a live run at 95% weekly usage. Real usage cannot be raised to 95% on purpose; it needs a week when the account really reaches it.
