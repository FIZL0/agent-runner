#!/usr/bin/env python3
"""B963: a task the plan has ticked (done or dropped) is not on the page's Needs you, even when its text still says
BLOCKED: DECIDE:, and the page lists what `run needs` lists.

    python3 tests/test_needs_page_settled.py        (no network; a second or two)
"""
from __future__ import annotations

import datetime as dt
import tempfile
from pathlib import Path

from _check import check, git, report

from agent_runner import state as state_m  # noqa: E402

ASK = 'BLOCKED: DECIDE: Want me to queue the change? [Yes / No] (asked 2026-11-21 19:46)'


def make(t: Path) -> Path:
    root = t / 'proj'
    root.mkdir()
    git(root, 'init', '-q')
    (root / 'runner.toml').write_text('[run]\nremote = false\ntest = "true"\n[git]\npush = false\n', encoding='utf-8')
    (root / '.gitignore').write_text('.runner/\n', encoding='utf-8')
    (root / '.runner').mkdir()
    (root / 'plan').mkdir()
    # F81 dropped (ticked in DONE.md) while a stale blocked copy is left in TODO.md; F82 ticked in TODO.md; F83 open
    (root / 'plan' / 'TODO.md').write_text(
        '# TODO\n\n### Queue\n\n'
        f'- [~] **F81** queue the change {ASK}\n'
        f'- [x] **F82** another one {ASK}\n'
        f'- [~] **F83** still open {ASK}\n', encoding='utf-8')
    (root / 'plan' / 'DONE.md').write_text(
        f'# DONE\n\n- [x] **F81** queue the change {ASK} — dropped: dropped from Needs you\n', encoding='utf-8')
    git(root, 'add', '-A')
    git(root, 'commit', '-qm', 'start')
    state_m.init(root)
    return root


def main() -> int:
    from agent_runner import status, ui_model
    needs_rows = ui_model.needs_rows
    with tempfile.TemporaryDirectory() as t:
        make(Path(t))
        from agent_runner import state as S
        status.C = S.C  # status took `C` at import, before this project's init
        w = status.waiting_ok()
        ids = [x[1] for x in w]
        check('F81' not in ids, 'a dropped task with BLOCKED: DECIDE: text is not waiting', ids)
        check('F82' not in ids, 'a done task with BLOCKED: DECIDE: text is not waiting', ids)
        check('F83' in ids, 'an open blocked task still is', ids)
        needs, _ = needs_rows(w, dt.datetime.now())
        page = [n['id'] for n in needs]
        check(page == ids, "the page's Needs you is the same list", (page, ids))
    return report([])


if __name__ == '__main__':
    raise SystemExit(main())
