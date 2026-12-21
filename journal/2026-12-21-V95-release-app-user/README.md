# V95 Release after the app user

First pass: F824 parts a-e were open, so blocked with --after.

Reopened once F824a-e landed. 0.131.0 (V86) already shipped F824, a, b, c; Unreleased held F824e (REFERENCE
"App user" section) and F823b. All five app_user test suites pass. `agent-runner settings` still does not list
`[app_user]` (read straight from runner.toml); judged a listing gap, not a missing feature, so released anyway and
filed B1188 for it. Bumped 0.131.0 -> 0.132.0 (new features, minor), moved Unreleased under the new heading with a
plain note on how a project turns the app user on.

**Not verified**: release workflow and `gh release view v0.132.0`: they run after the merge (runner checks).
Lumen's setup task on omarchy-desktop starting: happens after the release, on another machine's run.
