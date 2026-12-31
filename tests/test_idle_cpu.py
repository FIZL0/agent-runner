"""B1352: an open run page at rest does not work the same titles and links out again every snapshot.

    python3 tests/test_idle_cpu.py
"""
from __future__ import annotations

from unittest import mock

from _check import check, eq, report

from agent_runner import merge_rows as M  # noqa: E402
from agent_runner import plan_concepts as PC  # noqa: E402
from agent_runner import ui_model_queue as Q  # noqa: E402


def test_titles_cached() -> None:
    """short_title and after_name are pure: a second ask of the same line is answered without working it out."""
    rest = 'Release: bump the version (user 2026-11-19: "x") and tag it | files: a.py'
    PC.short_title.cache_clear()
    Q.after_name.cache_clear()
    a = Q.after_name(rest)
    misses = PC.short_title.cache_info().misses
    eq(Q.after_name(rest), a, 'the same name')
    eq(Q.after_name(rest), 'Release', 'its name')
    eq(PC.short_title.cache_info().misses, misses, 'the second ask works nothing out again')
    eq(PC.short_title(rest, 200), PC.short_title(rest, 200), 'short_title the same')
    check(PC.short_title.cache_info().hits >= 1, 'short_title answered from its cache')


def test_link_miss_not_looked_again() -> None:
    """A merging task with no session link yet is not looked for in the slot logs every snapshot, only after
    LOOK_AGAIN; once it leaves merging it is forgotten."""
    M.LINKS.clear()
    M.MISSED.clear()
    asked = []
    with mock.patch('agent_runner.watch.last_session', side_effect=lambda t: asked.append(t) or None), \
            mock.patch.object(M, 'log_lines', lambda: []), mock.patch.object(M, 'live_gates', lambda: []):
        st = {'merging': ['F1']}
        for _ in range(3):
            M.rows(st, {}, lambda sid: '')
        eq(asked, ['F1'], 'looked for once')
        M.MISSED['F1'] -= M.LOOK_AGAIN
        M.rows(st, {}, lambda sid: '')
        eq(asked, ['F1', 'F1'], 'again after LOOK_AGAIN')
        M.rows({}, {}, lambda sid: '')
        eq(M.MISSED, {}, 'forgotten once it is not merging')


def test_rest_builds_less() -> None:
    """The snapshot of a run at rest (the same but for its `at`) is built less and less often, up to REST; a change,
    or fresh(), builds every TICK again."""
    from agent_runner import web_snapshot as WS
    n = [0]
    def make():
        n[0] += 1
        return {'at': n[0], 'x': 1}
    s = WS.Snapshots(make)
    clock = [1000.0]
    with mock.patch.object(WS.time, 'monotonic', lambda: clock[0]), mock.patch.object(WS, 'with_chat_order', lambda d: d):
        s.get()
        for _ in range(8):
            clock[0] += WS.TICK
            s.get()
        check(n[0] <= 5, 'at rest: fewer builds than one each TICK', n[0])
        eq(s.every, WS.REST, 'up to REST')
        s.fresh()
        eq(s.every, WS.TICK, 'fresh: every TICK again')


if __name__ == '__main__':
    raise SystemExit(report([test_titles_cached, test_link_miss_not_looked_again, test_rest_builds_less]))
