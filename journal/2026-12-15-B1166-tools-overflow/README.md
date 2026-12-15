# B1166 Tools page overflows at 390px

Before (main's code): `python3 tests/test_tools_page.py` failed: FAIL shot at 390, FAIL no sideways overflow at 390 — "past the edge: span.v-bad 432px".
Cause: the status line under a tool's name (`.toolhead .grow>.small`) was `white-space:nowrap` with an ellipsis; the long "nothing answers on its port · checked … · web page failed" kept its span 432px wide, which the overflow check counts.
Fix: that line wraps (`overflow-wrap:anywhere`), in agent_runner/page/120-tools.css; the whole state is now readable on a phone.
After: same test, all checks passed (390 and 1280, no overflow).

**Not verified**: none.
