# F804 Review buttons and the code window, from the lab

- Applied keep-20261214-224507.patch with `git apply --reject`; only the takeSnap hunk of 180-live.js failed (it needed `labShown`, from lab commit cf227ac2a, which is not on main).
- The lab fixture files (064-lab-*, 134/135-lab-*, hooks in 020/130/131/132/180) call `labSnap`/`labRan`/`labNo` from that commit too, so they broke test_web_review and test_tools_terminal (ReferenceError labSnap). Split: this task keeps the Review-view part (icons on Approve/Not this/Ask/Chat, See the code dialog, dialog guards); F804a takes the lab helpers plus the fixtures.
- Passed: test_page_js, page_css, page_logic, page_only, web_review, review_buttons, web_needs, tools_terminal, web_live, web_work_swipe.

**Not verified**
- Looking at it in the lab at 390 and 1280: the lab has no changes to review until F804a's fixtures land, and the real snapshot carries no `changes[].diff`, so the code window cannot be opened here yet. F804a's check covers the shots.
