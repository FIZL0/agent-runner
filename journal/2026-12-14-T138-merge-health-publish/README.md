# T138: run the check "publishing the merge health report to claude.ai"

- Built the report from the live runs: `python3 -m agent_runner.merge_health --dry /tmp/t138/merge-health.html`
  (7 runs here and on ryha; 2 things off: agent-runner repairs/evictions, lumen slow merges).
- Published it the way `run_check` does (`page_copy.publish_page('merge-health', …)` after `state.init()`):
  it returned `/concept/merge-health`, the local copy in `.runner/concepts/merge-health.html`.
  Log: "no claude.ai page without Claude Code". Reason: this machine's `[models] feed` is
  `copilot:claude-haiku-5.5`, another provider, so `feed_on_harness()` is true and the design (F406e) keeps the
  run page copy as the report. That is the intended fallback, and it worked.
- Tried first: importing `page_copy` before `state.init()` fails (`C` is None); `run_check` imports it after
  init, so the real path is fine. No code change.

**Not verified**: the claude.ai copy itself; it needs `[models] feed` set to a Claude model, a setting the person chose.
