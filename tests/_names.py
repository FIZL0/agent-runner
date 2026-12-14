"""C105: set or stand in for a runner name where tests used `runner.X = v` and `mock.patch.object(runner, 'X', v)`.

A name some runner modules hold (each imported it by name) is changed in all of them (`state.share`), as the old
`runner.X = v` did; `patched` puts every module's value back on exit."""
from __future__ import annotations

import contextlib
import sys
from unittest import mock

from agent_runner.state import FAMILY, share  # noqa: F401  (share: tests call it for a plain assignment)


def value(name):
    """What the first runner module that holds `name` has for it."""
    for m in FAMILY:
        mod = sys.modules.get(f'agent_runner.{m}')
        if mod is not None and name in vars(mod):
            return vars(mod)[name]
    raise AttributeError(name)


@contextlib.contextmanager
def patched(name, new=mock.DEFAULT, **kw):
    """Stand `new` (default a MagicMock built with `kw`) in for `name` in every runner module that holds it."""
    holders = []
    for m in FAMILY:
        mod = sys.modules.get(f'agent_runner.{m}')
        if mod is not None and name in vars(mod) and all(mod is not h for h, _ in holders):
            holders.append((mod, vars(mod)[name]))
    if not holders:
        raise AttributeError(f'no runner module holds {name}')
    if new is mock.DEFAULT:
        new = mock.MagicMock(**kw)
    share(**{name: new})
    try:
        yield new
    finally:
        for mod, old in holders:
            vars(mod)[name] = old


class _Names:
    """`N.x = v` (also in a tuple target) sets x in every runner module that holds it, as `runner.x = v` did."""

    def __setattr__(self, name, value):
        share(**{name: value})


N = _Names()
