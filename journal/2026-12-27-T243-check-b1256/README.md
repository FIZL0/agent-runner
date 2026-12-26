# T243: check B1256 (forced run at 95% weekly)
Ran status.cap_held_line (the path `status` uses) on a run state with seven_day 95, forced True:
prints "caps ignored: weekly usage 95% (cap 90%)..." and no HELD; forced False prints HELD. tests/test_background_caps.py passes.
**Not verified**: a real live run at 95% weekly usage: the live run is at low weekly usage now (resets in 126 h); cannot raise real usage on demand.
