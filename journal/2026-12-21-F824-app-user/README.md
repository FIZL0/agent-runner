# F824 App user, part 1

Split F824 (size 28) into F824 (this: app_user.py reads [app_user], tag, commit, brief text) and F824a (auto queue),
F824b (brief wiring), F824c (token cap/cost), F824d (screenshot privacy), F824e (docs).
Read [app_user] straight from the toml file, not via config.py DEFAULTS, to keep out of the shared config file.
Check: tests/test_app_user.py passes (19 checks).

**Not verified**: none for this part; nothing uses the module until F824b.
