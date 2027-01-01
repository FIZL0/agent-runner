# T339: re-run tests/test_runner.py under load

Ran the whole suite once (load ~10): "all checks passed", exit 0. No check failed with the proj-cwd FileNotFoundError.
After the pass, a leaked `stop-now` daemon thread printed a FileNotFoundError traceback (config.toplevel on a removed
test repo via S.forced()). Harmless to the exit code; filed B1378 to make it tolerate a missing folder. No code change here.

**Not verified**: more than one run under load (only one run done).
