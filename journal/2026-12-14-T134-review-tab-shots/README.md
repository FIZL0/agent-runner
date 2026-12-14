# T134: fresh Review tab screenshots

Built the page as tests/test_web_review.py does (page_file, real page with fake snapshot, #keep so it ends on Review) and took `run shot` at 390 and 1280: no overflow; Review lists both changes with Approve each, Approve all 2, Not this / Ask; sidebar shows Review with badge 2 under Needs you; phone tab bar keeps five tabs. Looks right, no code change.

**Not verified**
- Dark theme: the file page reads its own theme setting, so --dark shows light (as in F733d).
