# C113
Added cached_state (size,mtime) and prune_notes (14 days, hourly) in control_misc; hooked prune in controls(). Snapshot already cached.
**Not verified**: live CPU drop; other control_state callers (outside listed files) still parse uncached.
