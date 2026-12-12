# F754 mode ladder: rapid, normal, careful, production

- config.MODES gains 'normal' and DEFAULT_MODE = 'normal'; normal and rapid both set done_test = "true" unless
  done_test/affected_tests is set by hand. careful keeps old behaviour (done runs affected_tests or test).
- rapid's "merge runs only test_since": test_since is a project command, so rapid uses it when set (unchanged).
- Settings picker (124-settings-behaviour.js) and setting_words offer Normal; page test expects normal default.
- REFERENCE mode lines rewritten.
- 2nd attempt: the first (wip/F754) was parked because its merge batch's gate ran past 14400s, not for its own
  failure; cherry-picked onto the B1096 base, dropping the duplicate [run] stall line B1096 already documents.
- Filed F785: the first-run mode question (walk) still writes careful.

**Not verified**: none beyond the suites run (test_config, test_page_settings, test_walk pass).
