# F717 pause line on the run page

status_rows (ui_model_snapshot.py) appends status.pause_line when a run is up: a pause over 30 min, or the run-alone hold. Test in test_status_f124.
The file is ui_model_snapshot.py, not ui_model.py (the brief named the re-export module).

**Not verified**: the page look by screenshot; the line is a plain status row like "paused", drawn by existing code.
