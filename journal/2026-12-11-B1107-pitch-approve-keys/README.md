# B1107: run page's Approve on a pitch sends the shown change keys

Reproduced: new test `test_pitch_keys_b1107` (tests/test_ui_model_actions.py) failed on main's code
(`run_control`/`answer_argv` took no keys; Approve ran `pitch approve pitch1` with nothing named), passes after.

Fix, along the whole path:
- `ui_model_queue`: a PITCH row's `changes` now carry each change's `key`.
- page `183-click.js`: a PITCH answer button sends those keys; `030-shared.logic.js` `controlReq` puts them in args.
- `ui_model_controls.run_control/_run_control` take `keys` and pass them to `U.answer`.
- `ui_model_need`'s two `answer` wrappers (F192d3, F611) pass `keys` on — first try missed them and broke
  test_answers_f180 (TypeError hidden as a not-ok result); fixed.
- `ui_model_actions.answer/answer_argv`: `pitch approve ID KEY..` (pitch.approve already filters by key, F733e).

Files beyond the brief's list (controls, need, queue, 030/183 page JS) were needed: the keys must travel from the
row to the command.

**Not verified**: no click in a real browser on a live pitch (no pitch waits on this machine); the JS path is
covered only by reading and the page suites.
