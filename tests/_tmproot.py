"""T300: for a suite that does not import _check: every temp folder it makes (tempfile with
no dir) goes under one root of its own, removed when the suite ends, so nothing leaks into
/tmp (leaked unnamed tmp* folders ran /tmp out of inodes, B1346). Import it before the first
mkdtemp. `python3 tools/tmp_leaks.py` finds suites that still leak."""
import atexit
import os
import shutil
import tempfile

ROOT = tempfile.mkdtemp(prefix='agent-runner-test-')
tempfile.tempdir = ROOT
for _k in ('TMPDIR', 'TEMP', 'TMP'):
    os.environ[_k] = ROOT
atexit.register(shutil.rmtree, ROOT, True)
