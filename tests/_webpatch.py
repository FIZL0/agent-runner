"""C80a: patch a name of `web` the way a test means it: in `web` and in the module that now defines it (web_urls,
web_pick, web_session, web_acts, web_terminal), so the code in either sees the stand-in."""
from __future__ import annotations

from unittest import mock

from agent_runner import web_acts, web_pick, web_session, web_terminal, web_urls
from agent_runner import web_commands, web_home, web_snapshot, web_upload

MODULES = (web_urls, web_pick, web_session, web_acts, web_terminal, web_snapshot, web_commands, web_upload, web_home)


class WP:
    """Like `mock.patch.object(W, name, value)`; also patches the module that defines `name`."""

    def __init__(self, W, name: str, value=None, **kw) -> None:
        self.ps = [mock.patch.object(m, name, *([value] if not kw else []), **kw) for m in (W, *MODULES) if hasattr(m, name)]

    def start(self) -> None:
        for p in self.ps:
            p.start()

    def stop(self) -> None:
        for p in reversed(self.ps):
            p.stop()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *a) -> None:
        self.stop()
