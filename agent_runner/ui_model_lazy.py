"""C79a: `U`, the run page model (`ui_model`) as the modules split out of it read it: a name is looked up on `ui_model` when
it is used, so no module imports `ui_model` at its top (they would import in a cycle), and a test that sets
`ui_model.X` reaches the code that reads `U.X`."""

from __future__ import annotations


class _Model:
    def __getattr__(self, name: str):
        from agent_runner import ui_model
        return getattr(ui_model, name)


U = _Model()
