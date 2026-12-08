# C79a ui_model_queue/_snapshot/_actions/_controls as normal modules

- Each has its own imports; what it needs of the other ui_model parts it reads as `U.name` (ui_model_lazy.U looks the name up on ui_model when used: a top import would make an import cycle, which test_runner forbids).
- ui_model imports the four and re-exports their names; PARTS keeps the rest (chat, need, concept, sheet, settings).
- Tests that swapped `U.RUN` / `U.SEND` (mutable holders now owned by ui_model_actions) patch `ui_model_actions` (UA) instead.
- Names tests patch on U (call, row_of, _state, ...) are read as `U.name` inside their own module so patches still reach them.
- Tried: top-level `from agent_runner import ui_model as U` (cycle test failed; ACTIONS built at import).
- Whole suite passes.

**Not verified**: none
