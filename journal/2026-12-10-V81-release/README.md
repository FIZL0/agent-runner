# V81 release 0.118.0

Bumped 0.117.0 -> 0.118.0 (minor: no breaking changes in Unreleased), moved Unreleased entries.

**Not verified**: release workflow and gh release view run after merge (runner checks).

Gate failed first: status crashed (watch_usage imported state.C as None at import, from C93). Fixed to read state.C at call time.
